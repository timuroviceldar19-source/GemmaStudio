import email.message
import email.parser
import io
from typing import Dict, Any, Optional

class MultipartPart:
    def __init__(self, name: str, filename: Optional[str], content: bytes, content_type: str):
        self.name = name
        self.filename = filename
        self.content = content
        self.content_type = content_type
        self.file = io.BytesIO(content)

class MultipartForm:
    def __init__(self, parts: Dict[str, MultipartPart]):
        self.parts = parts

    def getvalue(self, name: str) -> Optional[str]:
        part = self.parts.get(name)
        if part:
            return part.content.decode('utf-8', errors='ignore')
        return None

    def __getitem__(self, name: str) -> Optional[MultipartPart]:
        return self.parts.get(name)

    def __contains__(self, name: str) -> bool:
        return name in self.parts

def parse_multipart(fp, headers) -> MultipartForm:
    content_type = headers.get('Content-Type', '')
    content_length = int(headers.get('Content-Length', '0'))
    
    if not content_type.startswith('multipart/form-data'):
        return MultipartForm({})

    # Construct a byte string that looks like an email with headers
    # The email parser expects headers followed by a blank line and then the body
    header_lines = []
    for key, value in headers.items():
        header_lines.append(f"{key}: {value}")
    
    header_blob = "\r\n".join(header_lines).encode('ascii') + b"\r\n\r\n"
    body_blob = fp.read(content_length)
    
    parser = email.parser.BytesParser()
    msg = parser.parsebytes(header_blob + body_blob)
    
    parts = {}
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_maintype() == 'multipart':
                continue
                
            name = None
            filename = None
            
            # Extract name and filename from Content-Disposition
            cd = part.get('Content-Disposition', '')
            if cd:
                # Basic parsing of Content-Disposition: form-data; name="draft_id"
                for param in cd.split(';'):
                    param = param.strip()
                    if param.startswith('name='):
                        name = param[5:].strip('"')
                    elif param.startswith('filename='):
                        filename = param[9:].strip('"')
            
            if name:
                content = part.get_payload(decode=True)
                if content is None:
                    content = b""
                parts[name] = MultipartPart(
                    name=name,
                    filename=filename,
                    content=content,
                    content_type=part.get_content_type()
                )
                
    return MultipartForm(parts)
