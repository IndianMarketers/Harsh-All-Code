"""
Unit tests for Indian Marketers Careers - File Uploader & Security Logic
"""
import io
import os
import unittest
import zipfile

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {'pdf', 'docx'}
ALLOWED_MIMES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/msword',
    'application/zip',
}
DANGEROUS_EXTS = {'php', 'phtml', 'phar', 'exe', 'sh', 'js', 'py', 'pl', 'cgi', 'asp', 'aspx', 'jsp'}

def validate_filename(filename):
    if not filename or "\0" in filename:
        return False, "Invalid filename"
    
    parts = filename.split('.')
    if len(parts) < 2:
        return False, "Missing extension"
    
    ext = parts[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, "Extension not allowed"
        
    # Check for double extensions
    if len(parts) > 2:
        for p in parts[:-1]:
            if p.lower() in DANGEROUS_EXTS:
                return False, "Dangerous double extension detected"
                
    return True, ""

def verify_magic_bytes(data: bytes, ext: str):
    if ext == 'pdf':
        return data.startswith(b'%PDF-')
    elif ext == 'docx':
        if not data.startswith(b'PK\x03\x04'):
            return False
        # Verify ZIP contains Word document or content types
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = z.namelist()
                return '[Content_Types].xml' in names or any('word/' in n for n in names)
        except Exception:
            return False
    return False


class TestFileUploader(unittest.TestCase):

    def test_allowed_filenames(self):
        valid_files = ["resume.pdf", "John_Doe_CV.docx", "my-portfolio.2026.pdf", "candidate_final.DOCX"]
        for fn in valid_files:
            valid, msg = validate_filename(fn)
            self.assertTrue(valid, f"Expected {fn} to be allowed, error: {msg}")

    def test_rejected_filenames(self):
        invalid_files = [
            "resume.exe",
            "script.php",
            "exploit.phtml",
            "resume.pdf.php",
            "candidate.php.pdf", # double extension
            "nullbyte\0.pdf",
            "noextension",
        ]
        for fn in invalid_files:
            valid, msg = validate_filename(fn)
            self.assertFalse(valid, f"Expected {fn} to be rejected")

    def test_pdf_magic_bytes(self):
        valid_pdf = b"%PDF-1.7\r\n\x00\x01\x02Sample PDF binary content"
        fake_pdf = b"This is just text masquerading as a PDF"
        php_pdf = b"<?php echo 'malicious'; ?>%PDF-"

        self.assertTrue(verify_magic_bytes(valid_pdf, 'pdf'))
        self.assertFalse(verify_magic_bytes(fake_pdf, 'pdf'))
        self.assertFalse(verify_magic_bytes(php_pdf, 'pdf'))

    def test_docx_magic_bytes(self):
        # Create genuine in-memory docx structure
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('[Content_Types].xml', '<Types></Types>')
            z.writestr('word/document.xml', '<w:document></w:document>')
        valid_docx = buf.getvalue()

        fake_docx = b"PK\x03\x04not-a-real-docx-file"
        text_file = b"Just plain text"

        self.assertTrue(verify_magic_bytes(valid_docx, 'docx'))
        self.assertFalse(verify_magic_bytes(fake_docx, 'docx'))
        self.assertFalse(verify_magic_bytes(text_file, 'docx'))


if __name__ == '__main__':
    unittest.main()
