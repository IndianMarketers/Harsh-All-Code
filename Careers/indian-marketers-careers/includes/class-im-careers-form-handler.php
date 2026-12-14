<?php
/**
 * Application Form Submission Handler
 *
 * Validates candidate inputs, verifies job eligibility, enforces rate limits,
 * handles resume processing, persists database records, and triggers notifications.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Form_Handler {

    /**
     * Rate limit: max submissions allowed per IP within the window
     */
    const RATE_LIMIT_COUNT = 5;

    /**
     * Rate limit window in seconds (10 minutes)
     */
    const RATE_LIMIT_WINDOW = 600;

    /**
     * Initialize form handling hooks
     */
    public static function init() {
        add_action('wp_ajax_im_careers_submit_application', array(__CLASS__, 'handle_submission'));
        add_action('wp_ajax_nopriv_im_careers_submit_application', array(__CLASS__, 'handle_submission'));

        // Handle standard POST fallback (progressive enhancement)
        add_action('init', array(__CLASS__, 'handle_post_fallback'));
    }

    /**
     * Process AJAX submission
     */
    public static function handle_submission() {
        check_ajax_referer('im_careers_apply_action', '_im_nonce');

        $response = self::process_application_data($_POST, $_FILES);

        if ($response['success']) {
            wp_send_json_success($response);
        } else {
            wp_send_json_error($response);
        }
    }

    /**
     * Handle non-AJAX POST submission fallback
     */
    public static function handle_post_fallback() {
        if (!isset($_POST['im_careers_action']) || $_POST['im_careers_action'] !== 'submit_application') {
            return;
        }

        if (!isset($_POST['_im_nonce']) || !wp_verify_nonce($_POST['_im_nonce'], 'im_careers_apply_action')) {
            wp_die(esc_html__('Security verification failed. Please refresh and try again.', 'indian-marketers-careers'), 403);
        }

        $result = self::process_application_data($_POST, $_FILES);
        $redirect_url = wp_get_referer() ? wp_get_referer() : home_url('/careers/');

        if ($result['success']) {
            $redirect_url = add_query_arg(array('im_status' => 'success', 'ref' => $result['ref_id']), $redirect_url);
        } else {
            $redirect_url = add_query_arg(array('im_status' => 'error', 'im_msg' => rawurlencode($result['message'])), $redirect_url);
        }

        wp_safe_redirect($redirect_url);
        exit;
    }

    /**
     * Core processing logic
     *
     * @param array $post_data
     * @param array $files_data
     * @return array
     */
    public static function process_application_data($post_data, $files_data) {
        // 0. Storage Security Gate: fail securely if private storage outside web root is unestablished
        $storage_check = IM_Careers_File_Uploader::verify_storage_security();
        if (!$storage_check['secure']) {
            return array(
                'success' => false,
                'message' => __('Candidate submissions are temporarily unavailable because private resume storage has not been established. Please contact recruitment at marketing@indianmarketers.in.', 'indian-marketers-careers'),
            );
        }

        // 1. Anti-spam honeypot check
        if (!empty($post_data['im_hp_check'])) {
            // Silently reject bot submissions
            return array(
                'success' => false,
                'message' => __('Invalid submission detected.', 'indian-marketers-careers'),
            );
        }

        // 2. IP Rate limiting
        $ip_address = sanitize_text_field($_SERVER['REMOTE_ADDR'] ?? '');
        if (!empty($ip_address) && self::is_rate_limited($ip_address)) {
            return array(
                'success' => false,
                'message' => __('Too many submissions from your connection. Please wait a few minutes before trying again.', 'indian-marketers-careers'),
            );
        }

        // 3. Job ID and Availability Validation
        $job_id = isset($post_data['job_id']) ? (int) $post_data['job_id'] : 0;
        $job_validation = IM_Careers_Job_Query::validate_job_for_application($job_id);

        if (!$job_validation['valid']) {
            return array(
                'success' => false,
                'message' => $job_validation['message'],
            );
        }

        $job_data = $job_validation['job'];
        $job_title = $job_data['title'];

        // 4. Candidate Full Name Validation (with safe mb_strlen fallback)
        $applicant_name = isset($post_data['applicant_name']) ? trim(sanitize_text_field($post_data['applicant_name'])) : '';
        if (empty($applicant_name)) {
            return array(
                'success' => false,
                'message' => __('Please enter your full name.', 'indian-marketers-careers'),
            );
        }

        $name_length = function_exists('mb_strlen') ? mb_strlen($applicant_name, 'UTF-8') : strlen($applicant_name);
        if ($name_length < 2 || $name_length > 100) {
            return array(
                'success' => false,
                'message' => __('Full name must be between 2 and 100 characters.', 'indian-marketers-careers'),
            );
        }

        // 5. Mobile Number Validation (supports India +91 and standard international formats)
        $mobile_number = isset($post_data['mobile_number']) ? trim(sanitize_text_field($post_data['mobile_number'])) : '';
        if (empty($mobile_number)) {
            return array(
                'success' => false,
                'message' => __('Please provide your mobile number.', 'indian-marketers-careers'),
            );
        }

        // Validate phone format: optional leading +, digits, dashes, spaces, 10 to 15 digits
        $digits_only = preg_replace('/[^0-9]/', '', $mobile_number);
        if (strlen($digits_only) < 10 || strlen($digits_only) > 15) {
            return array(
                'success' => false,
                'message' => __('Please enter a valid 10 to 15 digit mobile number.', 'indian-marketers-careers'),
            );
        }

        // 6. Recruitment Privacy Acknowledgement
        if (empty($post_data['privacy_acknowledged'])) {
            return array(
                'success' => false,
                'message' => __('Please acknowledge the recruitment privacy policy to submit your application.', 'indian-marketers-careers'),
            );
        }

        // 7. Resume File Validation & Secure Storage
        if (empty($files_data['resume']) || empty($files_data['resume']['tmp_name'])) {
            return array(
                'success' => false,
                'message' => __('Please upload your resume (PDF or DOCX, max 5 MB).', 'indian-marketers-careers'),
            );
        }

        $upload_result = IM_Careers_File_Uploader::process_upload($files_data['resume']);
        if (!$upload_result['success']) {
            return array(
                'success' => false,
                'message' => $upload_result['error'],
            );
        }

        $file_meta = $upload_result['data'];

        // 8. Store Application in Database
        $app_data = array(
            'job_id'               => $job_id,
            'job_title'            => $job_title,
            'applicant_name'       => $applicant_name,
            'mobile_number'        => $mobile_number,
            'resume_filename'      => $file_meta['stored_filename'],
            'resume_original_name' => $file_meta['original_name'],
            'resume_file_path'     => $file_meta['file_path'],
            'resume_mime'          => $file_meta['mime_type'],
            'resume_file_size'     => $file_meta['file_size'],
            'status'               => 'new',
            'email_status'         => 'pending',
            'ip_address'           => $ip_address,
        );

        $application_id = IM_Careers_Database::create_application($app_data);

        if (!$application_id) {
            // Cleanup uploaded file if database insert failed
            IM_Careers_File_Uploader::delete_file($file_meta['file_path']);
            return array(
                'success' => false,
                'message' => __('Database error: unable to save application. Please try again.', 'indian-marketers-careers'),
            );
        }

        // 9. Dispatch Email Notification
        IM_Careers_Mailer::send_application_notification($application_id);

        // Record submission in rate-limiter
        if (!empty($ip_address)) {
            self::increment_rate_limit($ip_address);
        }

        $ref_id = '#IMC-' . str_pad($application_id, 5, '0', STR_PAD_LEFT);

        return array(
            'success'        => true,
            'application_id' => $application_id,
            'ref_id'         => $ref_id,
            'message'        => sprintf(
                /* translators: %s: Application Reference ID */
                __('Thank you, %s! Your application for "%s" has been submitted successfully (Reference: %s). Our hiring team will review your profile shortly.', 'indian-marketers-careers'),
                esc_html($applicant_name),
                esc_html($job_title),
                esc_html($ref_id)
            ),
        );
    }

    /**
     * Check if client IP is currently rate-limited
     *
     * @param string $ip
     * @return bool
     */
    private static function is_rate_limited($ip) {
        $transient_key = 'im_careers_rl_' . md5($ip);
        $attempts = (int) get_transient($transient_key);

        return $attempts >= self::RATE_LIMIT_COUNT;
    }

    /**
     * Increment rate-limiting attempt counter
     *
     * @param string $ip
     */
    private static function increment_rate_limit($ip) {
        $transient_key = 'im_careers_rl_' . md5($ip);
        $attempts = (int) get_transient($transient_key);

        if ($attempts > 0) {
            set_transient($transient_key, $attempts + 1, self::RATE_LIMIT_WINDOW);
        } else {
            set_transient($transient_key, 1, self::RATE_LIMIT_WINDOW);
        }
    }
}
