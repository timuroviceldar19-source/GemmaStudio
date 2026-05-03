import os

ALLOWED_IMAGE_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.webp']

def is_allowed_image(filename):
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_IMAGE_EXTENSIONS

def sanitize_filename(filename):
    return os.path.basename(filename.replace('\\', '/'))

def get_base_images_dir():
    return os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs", "images"))

def get_draft_images_dir(draft_id):
    base_dir = get_base_images_dir()
    target_dir = os.path.abspath(os.path.join(base_dir, os.path.basename(draft_id)))
    if os.path.commonpath([base_dir, target_dir]) != base_dir:
        return None
    return target_dir

def get_asset_path(draft_id, filename):
    target_dir = get_draft_images_dir(draft_id)
    if not target_dir:
        return None
    
    filepath = os.path.abspath(os.path.join(target_dir, os.path.basename(filename)))
    if os.path.commonpath([target_dir, filepath]) != target_dir:
        return None
    return filepath

def generate_unique_filename(target_dir, sanitized_filename):
    name, ext = os.path.splitext(sanitized_filename)
    final_filename = sanitized_filename
    filepath = os.path.abspath(os.path.join(target_dir, final_filename))
    counter = 1
    while os.path.exists(filepath):
        final_filename = f"{name}_{counter}{ext}"
        filepath = os.path.abspath(os.path.join(target_dir, final_filename))
        counter += 1
    return final_filename, filepath
