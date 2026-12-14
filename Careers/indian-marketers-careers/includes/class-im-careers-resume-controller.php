<?php
/**
 * Secure Resume Download Controller
 *
 * Enforces authorization checks and nonce verification before serving resumes
 * through a secure binary stream. Prevents directory traversal and blocks direct web access.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Resume_Controller {

    /**
     * Initialize download endpoint
     */
    public static function init() {
        add_action('admin_post_im_careers_download_resume', array(__CLASS__, 'handle_download'));
    }

    /**
     * Process secure resume download request
     */
    public static function handle_download() {
        // Enforce user capability
        if (!current_user_can('edit_job_listings') && !current_user_can('manage_options')) {
            wp_die(esc_html__('You do not have permission to access applicant resumes.', 'indian-marketers-careers'), 403);
        }

        $app_id = isset($_GET['id']) ? (int) $_GET['id'] : 0;
        if ($app_id <= 0) {
            wp_die(esc_html__('Invalid application ID.', 'indian-marketers-careers'), 400);
        }

        // Verify nonce
        $nonce = isset($_GET['_wpnonce']) ? sanitize_text_field($_GET['_wpnonce']) : '';
        if (!wp_verify_nonce($nonce, 'im_careers_download_' . $app_id)) {
            wp_die(esc_html__('Security verification failed or expired. Please refresh the admin page.', 'indian-marketers-careers'), 403);
        }

        // Retrieve application record
        $application = IM_Careers_Database::get_application($app_id);
        if (!$application) {
            wp_die(esc_html__('Application record not found.', 'indian-marketers-careers'), 404);
        }

        $file_path = $application->resume_file_path;
        $upload_dir = IM_Careers_File_Uploader::get_upload_dir_path();

        if (!$upload_dir) {
            wp_die(esc_html__('Private storage is currently not configured.', 'indian-marketers-careers'), 500);
        }

        // Path traversal defense: verify file exists and resides within the designated private directory
        $real_target_dir = realpath($upload_dir);
        $real_file_path = realpath($file_path);

        $allowed_prefix = untrailingslashit($real_target_dir) . DIRECTORY_SEPARATOR;

        if (!$real_file_path || !$real_target_dir || strpos($real_file_path, $allowed_prefix) !== 0 || !is_file($real_file_path)) {
            wp_die(esc_html__('The requested resume file does not exist or has been removed.', 'indian-marketers-careers'), 404);
        }

        $file_size = filesize($real_file_path);
        $original_name = !empty($application->resume_original_name) ? $application->resume_original_name : basename($real_file_path);
        // Sanitize download filename for Content-Disposition
        $download_filename = sanitize_file_name($original_name);

        $mime_type = !empty($application->resume_mime) ? $application->resume_mime : 'application/octet-stream';

        // Clear output buffer
        if (ob_get_level()) {
            ob_end_clean();
        }

        // Send binary stream headers
        header('Content-Description: File Transfer');
        header('Content-Type: ' . $mime_type);
        header('Content-Disposition: attachment; filename="' . $download_filename . '"');
        header('Content-Transfer-Encoding: binary');
        header('Expires: 0');
        header('Cache-Control: private, no-store, must-revalidate');
        header('Pragma: no-cache');
        header('X-Content-Type-Options: nosniff');
        header('Content-Length: ' . $file_size);

        // Read and stream in 64KB chunks
        $handle = fopen($real_file_path, 'rb');
        if ($handle !== false) {
            while (!feof($handle)) {
                echo fread($handle, 65536);
                flush();
            }
            fclose($handle);
        }

        exit;
    }

    /**
     * Generate secure download URL for an application
     *
     * @param int $app_id
     * @return string
     */
    public static function get_download_url($app_id) {
        return wp_nonce_url(
            admin_url('admin-post.php?action=im_careers_download_resume&id=' . (int) $app_id),
            'im_careers_download_' . (int) $app_id
        );
    }
}
