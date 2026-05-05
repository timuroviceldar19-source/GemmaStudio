import http.server
import socketserver
import urllib.parse
import datetime
import os
import uuid
import cgi
import mimetypes

from studio.models import Draft
from studio.storage import get_draft, save_draft, init_storage
from studio.generator import generate_package
from studio.rendering import render_list, render_draft
from studio.exporter import export_draft_package, get_exports_dir, sanitize_export_filename, is_within_directory
from studio.demo import seed_demo_drafts
import studio.assets as assets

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
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(render_list(
                status_filter=status_filter,
                content_type_filter=content_type_filter,
                query=query,
            ).encode('utf-8'))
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
            html_res, code = render_draft(draft_id)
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
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    'REQUEST_METHOD': 'POST',
                    'CONTENT_TYPE': self.headers['Content-Type'],
                    'CONTENT_LENGTH': self.headers.get('Content-Length', '-1')
                }
            )
            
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
            if topic and content_type:
                draft_id = f"draft_{uuid.uuid4().hex}"
                generated_content = generate_package(topic, content_type)
                draft = Draft(
                    id=draft_id,
                    status="draft",
                    content_type=content_type,
                    topic=topic,
                    telegram_text=generated_content["telegram_text"],
                    threads_text=generated_content["threads_text"],
                    instagram_caption=generated_content["instagram_caption"],
                    hashtags=generated_content["hashtags"],
                    alt_text=generated_content["alt_text"],
                    hook_variants=generated_content["hook_variants"]
                )
                save_draft(draft)
            self.send_response(303)
            self.send_header('Location', '/')
            self.end_headers()
            
        elif self.path == '/update_status':
            draft_id = params.get('draft_id', [''])[0]
            status = params.get('status', [''])[0]
            if draft_id and status:
                draft = get_draft(draft_id)
                if draft:
                    draft.status = status
                    draft.updated_at = datetime.datetime.utcnow().isoformat()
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
                    
                    draft.telegram_text = telegram_text.replace('\r\n', '\n')
                    draft.threads_text = threads_text.replace('\r\n', '\n')
                    draft.instagram_caption = instagram_caption.replace('\r\n', '\n')
                    draft.alt_text = alt_text.replace('\r\n', '\n')
                    
                    hashtags_list = [h.strip() for h in hashtags_str.split(' ') if h.strip()]
                    draft.hashtags = hashtags_list
                    
                    hooks_list = [h.strip() for h in hook_variants_str.replace('\r\n', '\n').split('\n') if h.strip()]
                    draft.hook_variants = hooks_list
                    
                    draft.updated_at = datetime.datetime.utcnow().isoformat()
                    save_draft(draft)
            self.send_response(303)
            self.send_header('Location', f'/draft/{urllib.parse.quote(draft_id)}')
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
