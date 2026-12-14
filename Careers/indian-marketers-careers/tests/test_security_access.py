"""
Unit tests for Indian Marketers Careers - Security Access, Outside-Webroot Verification,
and Path Traversal Prevention
"""
import os
import re
import unittest

def is_strictly_outside_webroot(path: str, web_roots: list) -> bool:
    if not path or not web_roots:
        return False

    real_target = os.path.realpath(path)
    for root in web_roots:
        real_root = os.path.realpath(root)
        root_with_sep = real_root.rstrip(os.sep) + os.sep
        target_with_sep = real_target.rstrip(os.sep) + os.sep

        # Target is inside web root or is the root itself
        if target_with_sep.startswith(root_with_sep) or real_target == real_root:
            return False
        # Windows case-insensitive match
        if target_with_sep.lower().startswith(root_with_sep.lower()) or real_target.lower() == real_root.lower():
            return False

    return True

def is_safe_path(requested_path: str, base_dir: str) -> bool:
    try:
        real_base = os.path.realpath(base_dir)
        real_target = os.path.realpath(requested_path)
        return real_target.startswith(real_base.rstrip(os.sep) + os.sep) and os.path.isfile(real_target)
    except Exception:
        return False

def generate_random_filename(original_ext: str) -> str:
    import secrets
    token = secrets.token_hex(16)
    return f"resume_{token}.{original_ext.lower()}"


class TestSecurityAccess(unittest.TestCase):

    def setUp(self):
        self.test_dir = os.path.abspath("test_resumes_sandbox")
        os.makedirs(self.test_dir, exist_ok=True)

        self.valid_file = os.path.join(self.test_dir, "resume_abc123.pdf")
        with open(self.valid_file, "w") as f:
            f.write("dummy content")

        self.outside_file = os.path.abspath("test_outside_config.php")
        with open(self.outside_file, "w") as f:
            f.write("sensitive config")

    def tearDown(self):
        if os.path.exists(self.valid_file):
            os.remove(self.valid_file)
        if os.path.exists(self.outside_file):
            os.remove(self.outside_file)
        if os.path.exists(self.test_dir):
            os.rmdir(self.test_dir)

    def test_safe_path_allows_valid_file(self):
        self.assertTrue(is_safe_path(self.valid_file, self.test_dir))

    def test_safe_path_blocks_path_traversal(self):
        traversal_attempts = [
            os.path.join(self.test_dir, "..", "test_outside_config.php"),
            os.path.join(self.test_dir, "..", "..", "wp-config.php"),
            "/etc/passwd",
            "C:\\Windows\\System32\\drivers\\etc\\hosts",
            os.path.join(self.test_dir, "nonexistent.pdf"),
        ]
        for attempt in traversal_attempts:
            self.assertFalse(is_safe_path(attempt, self.test_dir), f"Attempt should be blocked: {attempt}")

    def test_strictly_outside_webroot_standard(self):
        doc_root = os.path.abspath("/var/www/html")
        private_dir = os.path.abspath("/var/www/private_resumes")
        web_roots = [doc_root]

        self.assertTrue(is_strictly_outside_webroot(private_dir, web_roots))

    def test_strictly_outside_webroot_rejects_inside_docroot(self):
        doc_root = os.path.abspath("/var/www/html")
        inside_uploads = os.path.abspath("/var/www/html/wp-content/uploads/im-careers-resumes")
        web_roots = [doc_root]

        self.assertFalse(is_strictly_outside_webroot(inside_uploads, web_roots))

    def test_strictly_outside_webroot_catches_subdirectory_installation(self):
        """
        Critical security test:
        If WordPress is in /var/www/html/blog/ and document_root is /var/www/html/,
        dirname(ABSPATH) is /var/www/html/ which IS inside document root!
        The system must catch this and reject it.
        """
        doc_root = os.path.abspath("/var/www/html")
        abspath = os.path.abspath("/var/www/html/blog")
        dirname_abspath = os.path.dirname(abspath)  # /var/www/html
        web_roots = [doc_root, abspath]

        self.assertFalse(
            is_strictly_outside_webroot(dirname_abspath, web_roots),
            "dirname(ABSPATH) inside DOCUMENT_ROOT must be rejected as web-accessible!"
        )

    def test_unauthenticated_url_simulation(self):
        """
        Simulate direct HTTP request mapping to private storage:
        Files stored in /var/www/private_resumes have NO URL path mapping under /var/www/html.
        """
        doc_root = os.path.abspath("/var/www/html")
        private_file = os.path.abspath("/var/www/private_resumes/resume_12345.pdf")

        # Check if private file can be addressed as relative to doc_root without path traversal
        rel = os.path.relpath(private_file, doc_root)
        self.assertTrue(rel.startswith(".."), "Private file must not have a direct web-accessible relative path")

    def test_random_filename_format(self):
        fn = generate_random_filename("PDF")
        pattern = r'^resume_[0-9a-f]{32}\.pdf$'
        self.assertTrue(re.match(pattern, fn), f"Filename {fn} does not match expected format")

    def test_random_filename_uniqueness(self):
        generated = {generate_random_filename("pdf") for _ in range(1000)}
        self.assertEqual(len(generated), 1000, "Collision detected in randomized filenames")


if __name__ == '__main__':
    unittest.main()
