import http.server
import socketserver
import urllib.parse
import datetime
import os
import mimetypes

from studio.storage import get_draft, save_draft, init_storage
from studio.config import load_env_file
from studio.draft_factory import create_draft_from_topic, regenerate_draft_content, DraftCreationError
from studio.generation_options import get_generation_option_fields
from studio.quality import check_draft_quality, reset_quality_check
from studio.rendering import render_list, render_draft, render_analytics, render_assets_manager
from studio.exporter import export_draft_package, get_exports_dir, sanitize_export_filename, is_within_directory
from studio.demo import seed_demo_drafts
import studio.assets as assets
from studio.multipart import parse_multipart

load_env_file()

APP_HOST = os.environ.get("APP_HOST", "127.0.0.1")
APP_PORT = int(os.environ.get("APP_PORT", 8765))

class GemmaStudioHandler(http.server.SimpleHTTPRequestHandler):
    
    def serve_asset(self, path, download=False):
        parts = path.strip('/').split('/')
        if len(parts) < 3:
            self.send_response(404)
            self.end_headers()
            return
            
        draft_id = urllib.parse.unquote(parts[1])
        filename = urllib.parse.unquote(parts[2])
        
        filepath = assets.get_asset_path(draft_id, filename)
        if not filepath or not os.path.exists(filepath):
            self.send_response(404)
            self.end_headers()
            return
            
        self.send_response(200)
        ext = os.path.splitext(filename)[1].lower()
        content_type = mimetypes.types_map.get(ext, 'application/octet-stream')
        self.send_header('Content-Type', content_type)
        if download:
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.end_headers()
        with open(filepath, 'rb') as f:
            self.wfile.write(f.read())
            
    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        if path == '/':
            qs = urllib.parse.parse_qs(parsed_url.query)
            status_filter = qs.get('status', [None])[0]
            content_type_filter = qs.get('content_type', [None])[0]
            query = qs.get('q', [None])[0]
            error = qs.get('error', [None])[0]
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(render_list(
                status_filter=status_filter,
                content_type_filter=content_type_filter,
                query=query,
                error=error,
            ).encode('utf-8'))
        elif path == '/analytics':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            html_res, code = render_analytics()
            self.wfile.write(html_res.encode('utf-8'))
        elif path == '/assets_manager':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            html_res, code = render_assets_manager()
            self.wfile.write(html_res.encode('utf-8'))
        elif path.startswith('/static/'):
            filename = path.replace('/static/', '', 1)
            safe_base = os.path.abspath('static')
            target_path = os.path.abspath(os.path.join(safe_base, urllib.parse.unquote(filename)))
            
            if os.path.commonpath([safe_base, target_path]) != safe_base or not os.path.isfile(target_path):
                self.send_response(404)
                self.end_headers()
                return
                
            self.send_response(200)
            ext = os.path.splitext(target_path)[1].lower()
            if ext == '.css':
                content_type = 'text/css'
            elif ext == '.js':
                content_type = 'application/javascript'
            else:
                content_type = mimetypes.types_map.get(ext, 'application/octet-stream')
            
            self.send_header('Content-Type', content_type)
            self.end_headers()
            with open(target_path, 'rb') as f:
                self.wfile.write(f.read())
        elif path.startswith('/draft/'):
            draft_id = urllib.parse.unquote(path.split('/draft/')[-1])
            qs = urllib.parse.parse_qs(parsed_url.query)
            error = qs.get('error', [None])[0]
            notice = qs.get('notice', [None])[0]
            html_res, code = render_draft(draft_id, error=error, notice=notice)
            self.send_response(code)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            if isinstance(html_res, str):
                self.wfile.write(html_res.encode('utf-8'))
        elif path.startswith('/assets/'):
            self.serve_asset(path, download=False)
        elif path.startswith('/download/'):
            self.serve_asset(path, download=True)
        elif path.startswith('/exports/'):
            filename = path.replace('/exports/', '', 1)
            unquoted = urllib.parse.unquote(filename)
            stem, ext = os.path.splitext(unquoted)
            safe_stem = sanitize_export_filename(stem)
            if ext.lower() != '.zip' or not safe_stem or safe_stem != stem:
                self.send_response(404)
                self.end_headers()
                return
                
            safe_base = get_exports_dir()
            
            try:
                if '\0' in unquoted:
                    self.send_response(404)
                    self.end_headers()
                    return

                target_path = os.path.abspath(os.path.join(safe_base, f"{safe_stem}.zip"))
                if not is_within_directory(safe_base, target_path) or not os.path.isfile(target_path):
                    self.send_response(404)
                    self.end_headers()
                    return
            except (ValueError, TypeError):
                self.send_response(404)
                self.end_headers()
                return
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/zip')
            safe_dl_name = os.path.basename(target_path)
            self.send_header('Content-Disposition', f'attachment; filename="{safe_dl_name}"')
            self.end_headers()
            with open(target_path, 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()
            
    def do_POST(self):
        ctype = self.headers.get('Content-Type', '')
        
        if ctype.startswith('multipart/form-data'):
            form = parse_multipart(self.rfile, self.headers)
            
            if self.path == '/upload_asset':
                draft_id = form.getvalue('draft_id')
                file_item = form['asset_file'] if 'asset_file' in form else None
                
                if isinstance(draft_id, str) and file_item is not None:
                    filename = getattr(file_item, 'filename', None)
                    if isinstance(filename, str) and filename != '':
                        if assets.is_allowed_image(filename):
                            draft = get_draft(draft_id)
                            if draft:
                                sanitized_filename = assets.sanitize_filename(filename)
                                outputs_dir = assets.get_draft_images_dir(draft_id)
                                
                                if outputs_dir:
                                    os.makedirs(outputs_dir, exist_ok=True)
                                    final_filename, filepath = assets.generate_unique_filename(outputs_dir, sanitized_filename)
                                    
                                    with open(filepath, 'wb') as f:
                                        f.write(file_item.file.read())
                                            
                                    rel_path = f"outputs/images/{draft_id}/{final_filename}"
                                    if not getattr(draft, 'assets', None):
                                        draft.assets = []
                                        
                                    draft.assets.append({
                                        "kind": "image",
                                        "path": rel_path,
                                        "filename": final_filename
                                    })
                                    draft.updated_at = datetime.datetime.utcnow().isoformat()
                                    save_draft(draft)
                                
                if isinstance(draft_id, str) and draft_id:
                    self.send_response(303)
                    self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
                    self.end_headers()
                else:
                    self.send_response(400)
                    self.end_headers()
            else:
                self.send_response(404)
                self.end_headers()
            return
            
        # Handle application/x-www-form-urlencoded
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')
        params = urllib.parse.parse_qs(post_data, keep_blank_values=True)
        
        if self.path == '/create':
            topic = params.get('topic', [''])[0]
            content_type = params.get('content_type', [''])[0]
            generator_name = params.get('generator', [None])[0]
            content_brief = params.get('content_brief', [''])[0]
            generation_options = {field: params.get(field, [''])[0] for field in get_generation_option_fields()}
            if topic and content_type:
                try:
                    create_draft_from_topic(
                        topic,
                        content_type,
                        generator_name=generator_name,
                        generation_options=generation_options,
                        content_brief=content_brief,
                    )
                except DraftCreationError as exc:
                    self.send_response(303)
                    self.send_header('Location', f'/?error={urllib.parse.quote(str(exc))}')
                    self.end_headers()
                    return
            self.send_response(303)
            self.send_header('Location', '/')
            self.end_headers()
            
        elif self.path == '/update_status':
            draft_id = params.get('draft_id', [''])[0]
            status = params.get('status', [''])[0]
            note = params.get('note', [''])[0]
            if draft_id and status:
                draft = get_draft(draft_id)
                if draft:
                    old_status = draft.status
                    if not note:
                        note = f"Status changed from {old_status} to {status}."
                    draft.add_decision(note, from_status=old_status, to_status=status)
                    save_draft(draft)
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
            self.end_headers()
            
        elif self.path == '/mark_posted':
            draft_id = params.get('draft_id', [''])[0]
            platform = params.get('platform', [''])[0]
            if draft_id and platform in ['instagram', 'threads']:
                draft = get_draft(draft_id)
                if draft:
                    if platform not in draft.manual_posting:
                        draft.manual_posting[platform] = {}
                    draft.manual_posting[platform]['status'] = "posted_manually"
                    draft.updated_at = datetime.datetime.utcnow().isoformat()
                    save_draft(draft)
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
            self.end_headers()
            
        elif self.path == '/update_content':
            draft_id = params.get('draft_id', [''])[0]
            if draft_id:
                draft = get_draft(draft_id)
                if draft:
                    telegram_text = params.get('telegram_text', [''])[0]
                    threads_text = params.get('threads_text', [''])[0]
                    instagram_caption = params.get('instagram_caption', [''])[0]
                    hashtags_str = params.get('hashtags', [''])[0]
                    alt_text = params.get('alt_text', [''])[0]
                    hook_variants_str = params.get('hook_variants', [''])[0]
                    notes = params.get('notes', [''])[0]
                    
                    draft.telegram_text = telegram_text.replace('\r\n', '\n')
                    draft.threads_text = threads_text.replace('\r\n', '\n')
                    draft.instagram_caption = instagram_caption.replace('\r\n', '\n')
                    draft.alt_text = alt_text.replace('\r\n', '\n')
                    draft.notes = notes.replace('\r\n', '\n')
                    
                    hashtags_list = [h.strip() for h in hashtags_str.split(' ') if h.strip()]
                    draft.hashtags = hashtags_list
                    
                    hooks_list = [h.strip() for h in hook_variants_str.replace('\r\n', '\n').split('\n') if h.strip()]
                    draft.hook_variants = hooks_list
                    
                    reset_quality_check(draft)
                    draft.updated_at = datetime.datetime.utcnow().isoformat()
                    save_draft(draft)
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
            self.end_headers()

        elif self.path == '/update_checklist':
            draft_id = params.get('draft_id', [''])[0]
            item_key = params.get('item_key', [''])[0]
            is_checked = params.get('is_checked', [''])[0] == 'on'
            if draft_id and item_key:
                draft = get_draft(draft_id)
                if draft:
                    if not getattr(draft, 'manual_checklist', None):
                        draft.manual_checklist = {}
                    draft.manual_checklist[item_key] = is_checked
                    draft.updated_at = datetime.datetime.utcnow().isoformat()
                    save_draft(draft)
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
            self.end_headers()

        elif self.path == '/generate_image':
            draft_id = params.get('draft_id', [''])[0]
            image_prompt = params.get('image_prompt', [''])[0]
            if draft_id and image_prompt:
                from studio.image_generator import generate_image_with_together, ImageGenerationError
                try:
                    image_bytes = generate_image_with_together(image_prompt)
                    draft = get_draft(draft_id)
                    if draft:
                        outputs_dir = assets.get_draft_images_dir(draft_id)
                        if outputs_dir:
                            os.makedirs(outputs_dir, exist_ok=True)
                            sanitized_prompt = assets.sanitize_filename(image_prompt[:30].replace(' ', '_'))
                            if not sanitized_prompt:
                                sanitized_prompt = "generated"
                            base_filename = f"flux_{sanitized_prompt}.png"
                            final_filename, filepath = assets.generate_unique_filename(outputs_dir, base_filename)
                            
                            with open(filepath, 'wb') as f:
                                f.write(image_bytes)
                                    
                            rel_path = f"outputs/images/{draft_id}/{final_filename}"
                            if not getattr(draft, 'assets', None):
                                draft.assets = []
                                
                            draft.assets.append({
                                "kind": "image",
                                "path": rel_path,
                                "filename": final_filename
                            })
                            draft.updated_at = datetime.datetime.utcnow().isoformat()
                            save_draft(draft)
                            location = f'/draft/{urllib.parse.quote(draft_id)}?notice=Image%20generated%20successfully.'
                except ImageGenerationError as exc:
                    location = f'/draft/{urllib.parse.quote(draft_id)}?error={urllib.parse.quote(str(exc))}'
                except Exception as exc:
                    location = f'/draft/{urllib.parse.quote(draft_id)}?error={urllib.parse.quote("Generation failed: " + str(exc))}'
            else:
                location = '/?error=Draft%20ID%20and%20prompt%20are%20required.'
            
            self.send_response(303)
            self.send_header('Location', location)
            self.end_headers()

        elif self.path == '/check_quality':
            draft_id = params.get('draft_id', [''])[0]
            if draft_id:
                draft = get_draft(draft_id)
                if draft:
                    result = check_draft_quality(draft)
                    draft.updated_at = datetime.datetime.utcnow().isoformat()
                    save_draft(draft)
                    notice = f"Quality check: {result['status']}."
                    location = f'/draft/{urllib.parse.quote(draft_id)}?notice={urllib.parse.quote(notice)}'
                else:
                    location = '/?error=Draft%20not%20found.'
            else:
                location = '/?error=Draft%20ID%20is%20required.'
            self.send_response(303)
            self.send_header('Location', location)
            self.end_headers()

        elif self.path == '/regenerate_content':
            draft_id = params.get('draft_id', [''])[0]
            generator_name = params.get('generator', [None])[0]
            content_brief = params.get('content_brief', [None])[0]
            generation_options = {field: params.get(field, [''])[0] for field in get_generation_option_fields()}
            if draft_id:
                try:
                    regenerated = regenerate_draft_content(
                        draft_id,
                        generator_name=generator_name,
                        generation_options=generation_options,
                        content_brief=content_brief,
                    )
                    notice = f"Content regenerated with {regenerated.generated_by}."
                    location = f'/draft/{urllib.parse.quote(draft_id)}?notice={urllib.parse.quote(notice)}'
                except DraftCreationError as exc:
                    location = f'/draft/{urllib.parse.quote(draft_id)}?error={urllib.parse.quote(str(exc))}'
            else:
                location = '/?error=Draft%20ID%20is%20required.'
            self.send_response(303)
            self.send_header('Location', location)
            self.end_headers()
            
        elif self.path == '/delete_asset':
            draft_id = params.get('draft_id', [''])[0]
            filename = params.get('filename', [''])[0]
            if draft_id and filename:
                draft = get_draft(draft_id)
                if draft:
                    filepath = assets.get_asset_path(draft_id, filename)
                    if filepath:
                        if os.path.exists(filepath):
                            os.remove(filepath)
                        
                        sanitized_filename = assets.sanitize_filename(filename)
                        if getattr(draft, 'assets', None):
                            original_len = len(draft.assets)
                            draft.assets = [a for a in draft.assets if a.get('filename') != sanitized_filename]
                            if len(draft.assets) < original_len:
                                draft.updated_at = datetime.datetime.utcnow().isoformat()
                                save_draft(draft)
                            
                        try:
                            target_dir = os.path.dirname(filepath)
                            if os.path.isdir(target_dir) and not os.listdir(target_dir):
                                os.rmdir(target_dir)
                        except:
                            pass
                                
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
            self.end_headers()
            
        elif self.path == '/export_draft':
            draft_id = params.get('draft_id', [''])[0]
            if draft_id:
                export_draft_package(draft_id)
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
            self.end_headers()

        elif self.path == '/seed_demo':
            seed_demo_drafts()
            self.send_response(303)
            self.send_header('Location', '/?q=demo')
            self.end_headers()
            
        else:
            self.send_response(404)
            self.end_headers()

def run(host=APP_HOST, port=APP_PORT):
    init_storage()
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer((host, port), GemmaStudioHandler) as httpd:
        print(f"Serving at http://{host}:{port}")
        httpd.serve_forever()

if __name__ == "__main__":
    run()
