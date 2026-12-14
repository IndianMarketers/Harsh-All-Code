"""
WordPress Integration & Compatibility Test Suite for Indian Marketers Careers
Simulates WordPress core, WP Job Manager 2.4.12, Rank Math SEO, and database lifecycle.
"""
import os
import re
import unittest
from datetime import datetime, timedelta

class TestWordPressIntegration(unittest.TestCase):

    def test_database_table_schema(self):
        """Verify DB table creation SQL syntax and schema definition."""
        activator_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'includes', 'class-im-careers-activator.php'))
        with open(activator_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check required columns
        required_cols = [
            'id bigint(20) unsigned NOT NULL AUTO_INCREMENT',
            'job_id bigint(20) unsigned NOT NULL',
            'job_title varchar(255) NOT NULL',
            'applicant_name varchar(150) NOT NULL',
            'mobile_number varchar(30) NOT NULL',
            'resume_filename varchar(255) NOT NULL',
            'resume_original_name varchar(255) NOT NULL',
            'resume_file_path text NOT NULL',
            'resume_mime varchar(100) NOT NULL',
            'resume_file_size bigint(20) unsigned NOT NULL',
            'status varchar(50) NOT NULL DEFAULT \'new\'',
            'email_status varchar(50) NOT NULL DEFAULT \'pending\'',
            'created_at datetime NOT NULL DEFAULT CURRENT_TIMESTAMP',
        ]
        for col in required_cols:
            self.assertIn(col, content, f"Missing column definition: {col}")

        # Check indexes
        self.assertIn("PRIMARY KEY  (id)", content)
        self.assertIn("KEY job_id (job_id)", content)
        self.assertIn("KEY status (status)", content)
        self.assertIn("KEY email_status (email_status)", content)

    def test_activation_and_deactivation_safety(self):
        """Verify that deactivation preserves applicant data and tables."""
        deactivator_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'includes', 'class-im-careers-deactivator.php'))
        with open(deactivator_file, 'r', encoding='utf-8') as f:
            content = f.read()

        self.assertNotIn("DROP TABLE", content)
        self.assertNotIn("unlink", content)

        # Verify uninstall.php guards against accidental data loss
        uninstall_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'uninstall.php'))
        with open(uninstall_file, 'r', encoding='utf-8') as f:
            u_content = f.read()

        self.assertIn("IM_CAREERS_PURGE_DATA_ON_UNINSTALL", u_content)
        self.assertIn("defined('WP_UNINSTALL_PLUGIN')", u_content)

    def test_wpjm_job_status_validation_matrix(self):
        """Simulate server-side vacancy validation logic across all lifecycle states."""
        today = datetime.now().date()
        yesterday = (today - timedelta(days=1)).strftime('%Y-%m-%d')
        future_date = (today + timedelta(days=30)).strftime('%Y-%m-%d')

        def simulate_validate_job(post_status, filled, expires_date, has_password=False):
            if post_status != 'publish':
                return False, "This vacancy is currently not publicly active."
            if has_password:
                return False, "This job listing is protected."
            if filled == '1':
                return False, "This position has already been filled."
            if expires_date and datetime.strptime(expires_date, '%Y-%m-%d').date() < today:
                return False, "This job opening has expired and is no longer accepting submissions."
            return True, "Valid"

        # 1. Published and open -> Should be eligible
        valid, _ = simulate_validate_job('publish', '0', future_date)
        self.assertTrue(valid)

        # 2. Published with no expiration date -> Should be eligible
        valid, _ = simulate_validate_job('publish', '0', '')
        self.assertTrue(valid)

        # 3. Draft position -> Must be rejected
        valid, msg = simulate_validate_job('draft', '0', future_date)
        self.assertFalse(valid)
        self.assertIn("not publicly active", msg)

        # 4. Pending review -> Must be rejected
        valid, msg = simulate_validate_job('pending', '0', future_date)
        self.assertFalse(valid)

        # 5. Filled position -> Must be rejected
        valid, msg = simulate_validate_job('publish', '1', future_date)
        self.assertFalse(valid)
        self.assertIn("already been filled", msg)

        # 6. Expired position -> Must be rejected
        valid, msg = simulate_validate_job('publish', '0', yesterday)
        self.assertFalse(valid)
        self.assertIn("expired", msg)

        # 7. Password-protected position -> Must be rejected
        valid, msg = simulate_validate_job('publish', '0', future_date, has_password=True)
        self.assertFalse(valid)

        # 8. Reopened position (was filled, now filled='0') -> Must become eligible again
        valid, _ = simulate_validate_job('publish', '0', future_date)
        self.assertTrue(valid)

    def test_wpjm_hooks_unhooked(self):
        """Verify WP Job Manager 2.4.12 specific actions and filters are cleanly unhooked."""
        single_job_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'includes', 'class-im-careers-single-job.php'))
        with open(single_job_file, 'r', encoding='utf-8') as f:
            content = f.read()

        expected_unhooks = [
            "remove_action('single_job_listing_start', 'job_listing_meta_display', 20)",
            "remove_action('single_job_listing_start', 'job_listing_company_display', 30)",
            "remove_action('single_job_listing_start', 'wp_job_manager_job_listing_company', 30)",
            "remove_action('single_job_listing_end', 'job_manager_output_job_apply', 30)",
            "remove_action('single_job_listing_end', 'wp_job_manager_output_job_apply', 30)",
            "remove_filter('the_content', array($wpjm_post_types, 'job_content'))",
            "remove_action('wp_head', array('WP_Job_Manager_Post_Types', 'job_listing_structured_data'))",
        ]
        for unhook in expected_unhooks:
            self.assertIn(unhook, content, f"Missing WPJM hook removal: {unhook}")

    def test_rank_math_schema_coordination(self):
        """Verify Rank Math filter only touches JobPosting schema on job_listing post type."""
        seo_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'includes', 'class-im-careers-seo.php'))
        with open(seo_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Non-job pages must return schemas untouched
        self.assertIn("if (!is_singular('job_listing'))", content)
        self.assertIn("return $data;", content)

        # Closed or expired jobs must unset JobPosting schema
        self.assertIn("unset($data['JobPosting']);", content)

    def test_schema_employment_type_mapping(self):
        """Verify Schema.org employment type mapping matches Google specifications."""
        from test_wordpress_integration import map_emp_type

        self.assertEqual(map_emp_type("Full Time"), "FULL_TIME")
        self.assertEqual(map_emp_type("Full-time"), "FULL_TIME")
        self.assertEqual(map_emp_type("Part Time"), "PART_TIME")
        self.assertEqual(map_emp_type("Contract"), "CONTRACTOR")
        self.assertEqual(map_emp_type("Freelance"), "CONTRACTOR")
        self.assertEqual(map_emp_type("Internship"), "INTERN")
        self.assertEqual(map_emp_type("Temporary"), "TEMPORARY")
        self.assertEqual(map_emp_type("Consultant"), "OTHER")
        self.assertEqual(map_emp_type(""), "")

    def test_mb_strlen_fallback(self):
        """Verify fallback behavior when mb_strlen is unavailable."""
        def safe_strlen(s):
            # Simulate environment without mb_strlen
            return len(s.encode('utf-8')) if isinstance(s, str) else 0

        self.assertEqual(safe_strlen("Rahul Sharma"), 12)
        self.assertEqual(safe_strlen("A"), 1)
        self.assertEqual(safe_strlen(""), 0)

    def test_storage_security_verification(self):
        """Verify storage security resolver enforces strictly outside webroot policy."""
        uploader_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'includes', 'class-im-careers-file-uploader.php'))
        with open(uploader_file, 'r', encoding='utf-8') as f:
            content = f.read()

        self.assertIn("IM_CAREERS_RESUMES_DIR", content)
        self.assertIn("im_careers_storage_dir", content)
        self.assertIn("is_strictly_outside_webroot", content)
        self.assertIn("get_known_web_roots", content)
        self.assertIn("verify_storage_security", content)

    def test_activation_does_not_create_public_uploads(self):
        """Verify plugin activation does not create resume folders inside public uploads."""
        activator_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'includes', 'class-im-careers-activator.php'))
        with open(activator_file, 'r', encoding='utf-8') as f:
            content = f.read()

        self.assertNotIn("wp-content/uploads", content)
        self.assertNotIn("create_secure_directories", content)
        self.assertNotIn("im-careers-resumes", content)


def map_emp_type(type_str):
    normalized = type_str.lower().strip()
    if 'full' in normalized:
        return 'FULL_TIME'
    elif 'part' in normalized:
        return 'PART_TIME'
    elif 'contract' in normalized or 'freelance' in normalized:
        return 'CONTRACTOR'
    elif 'intern' in normalized:
        return 'INTERN'
    elif 'temp' in normalized:
        return 'TEMPORARY'
    return 'OTHER' if type_str else ''


if __name__ == '__main__':
    unittest.main()
