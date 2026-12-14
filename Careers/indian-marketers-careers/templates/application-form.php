<?php
/**
 * Template: Reusable Job Application Form
 *
 * Supports both progressive enhancement non-JS submission and vanilla JS AJAX submission.
 * Enforces verified private storage gate: disables submissions if private storage is not established.
 *
 * @var array $job Normalized job array
 */

if (!defined('ABSPATH')) {
    exit;
}

$job_id = isset($job['id']) ? (int) $job['id'] : get_the_ID();
$privacy_policy_url = get_privacy_policy_url() ?: home_url('/privacy-policy/');

// Check storage security gate
$storage_check = IM_Careers_File_Uploader::verify_storage_security();
$storage_ready = $storage_check['secure'];

// Check for non-JS submission redirect query parameters
$get_status = isset($_GET['im_status']) ? sanitize_key($_GET['im_status']) : '';
$get_ref = isset($_GET['ref']) ? sanitize_text_field($_GET['ref']) : '';
$get_msg = isset($_GET['im_msg']) ? sanitize_text_field(rawurldecode($_GET['im_msg'])) : '';
?>

<?php if (!$storage_ready) : ?>
    <div class="im-storage-disabled-box">
        <div class="im-form-alert is-error" role="alert">
            <p><?php esc_html_e('Online applications are temporarily undergoing system maintenance. Please email your application and resume directly to marketing@indianmarketers.in.', 'indian-marketers-careers'); ?></p>
        </div>

        <?php if (current_user_can('manage_options')) : ?>
            <div class="im-admin-storage-alert" style="background:#fff1f2;border:1px solid #fecdd3;border-radius:6px;padding:14px;margin-top:14px;font-size:13px;color:#9f1239;">
                <strong><?php esc_html_e('Administrator Configuration Warning:', 'indian-marketers-careers'); ?></strong>
                <p style="margin:6px 0 0 0;">
                    <?php echo esc_html($storage_check['reason']); ?>
                </p>
                <p style="margin:6px 0 0 0;font-family:monospace;font-size:12px;color:#881337;">
                    define('IM_CAREERS_RESUMES_DIR', '/absolute/path/outside/webroot/resumes');
                </p>
            </div>
        <?php endif; ?>
    </div>
<?php else : ?>
    <form class="im-application-form" id="im-application-form-<?php echo esc_attr($job_id); ?>" method="post" enctype="multipart/form-data" novalidate>
        <!-- Security and context fields -->
        <input type="hidden" name="action" value="im_careers_submit_application" />
        <input type="hidden" name="im_careers_action" value="submit_application" />
        <input type="hidden" name="job_id" value="<?php echo esc_attr($job_id); ?>" />
        <input type="hidden" name="_im_nonce" value="<?php echo esc_attr(wp_create_nonce('im_careers_apply_action')); ?>" />

        <!-- Anti-spam honeypot field (hidden from legitimate users) -->
        <div class="im-field-hp" aria-hidden="true" style="position:absolute;left:-9999px;opacity:0;">
            <label for="im_hp_check_<?php echo esc_attr($job_id); ?>"><?php esc_html_e('Leave this field blank', 'indian-marketers-careers'); ?></label>
            <input type="text" id="im_hp_check_<?php echo esc_attr($job_id); ?>" name="im_hp_check" tabindex="-1" autocomplete="off" />
        </div>

        <!-- Non-JS Server-Side Feedback Banner -->
        <?php if ($get_status === 'success') : ?>
            <div class="im-form-alert is-success" role="alert">
                <?php
                printf(
                    /* translators: %s: Application reference ID */
                    esc_html__('Thank you! Your application has been submitted successfully (Reference: %s). Our hiring team will review your profile shortly.', 'indian-marketers-careers'),
                    esc_html($get_ref)
                );
                ?>
            </div>
        <?php elseif ($get_status === 'error' && !empty($get_msg)) : ?>
            <div class="im-form-alert is-error" role="alert">
                <?php echo esc_html($get_msg); ?>
            </div>
        <?php endif; ?>

        <!-- AJAX Alert status message container -->
        <div class="im-form-alert" role="alert" aria-live="polite" style="display:none;"></div>

        <div class="im-form-fields-grid">
            <!-- Full Name -->
            <div class="im-form-group">
                <label for="im_applicant_name_<?php echo esc_attr($job_id); ?>" class="im-form-label">
                    <?php esc_html_e('Full Name', 'indian-marketers-careers'); ?> <span class="im-required">*</span>
                </label>
                <input
                    type="text"
                    id="im_applicant_name_<?php echo esc_attr($job_id); ?>"
                    name="applicant_name"
                    class="im-form-input"
                    required
                    maxlength="100"
                    placeholder="<?php esc_attr_e('e.g. Rahul Sharma', 'indian-marketers-careers'); ?>"
                    autocomplete="name"
                />
            </div>

            <!-- Mobile Number -->
            <div class="im-form-group">
                <label for="im_mobile_number_<?php echo esc_attr($job_id); ?>" class="im-form-label">
                    <?php esc_html_e('Mobile Number', 'indian-marketers-careers'); ?> <span class="im-required">*</span>
                </label>
                <input
                    type="tel"
                    id="im_mobile_number_<?php echo esc_attr($job_id); ?>"
                    name="mobile_number"
                    class="im-form-input"
                    required
                    maxlength="20"
                    placeholder="<?php esc_attr_e('e.g. +91 98765 43210', 'indian-marketers-careers'); ?>"
                    autocomplete="tel"
                />
                <span class="im-field-hint"><?php esc_html_e('Includes country code or 10-digit Indian mobile number.', 'indian-marketers-careers'); ?></span>
            </div>
        </div>

        <!-- Resume File Upload -->
        <div class="im-form-group">
            <label for="im_resume_<?php echo esc_attr($job_id); ?>" class="im-form-label">
                <?php esc_html_e('Resume / CV', 'indian-marketers-careers'); ?> <span class="im-required">*</span>
            </label>
            <div class="im-file-upload-wrapper">
                <input
                    type="file"
                    id="im_resume_<?php echo esc_attr($job_id); ?>"
                    name="resume"
                    class="im-form-file"
                    required
                    accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                />
                <div class="im-file-upload-ui">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
                    <span class="im-file-cta-text"><?php esc_html_e('Choose resume file or drag & drop here', 'indian-marketers-careers'); ?></span>
                    <span class="im-file-type-info"><?php esc_html_e('PDF or DOCX only (Maximum 5 MB)', 'indian-marketers-careers'); ?></span>
                    <span class="im-selected-filename" style="display:none;"></span>
                </div>
            </div>
        </div>

        <!-- Privacy Acknowledgement -->
        <div class="im-form-group im-checkbox-group">
            <label class="im-checkbox-label">
                <input type="checkbox" name="privacy_acknowledged" value="1" required class="im-form-checkbox" />
                <span class="im-checkbox-text">
                    <?php
                    printf(
                        /* translators: %s: Privacy policy URL */
                        wp_kses_post(__('I acknowledge that my submitted details and resume will be processed strictly for recruitment by Indian Marketers in accordance with the <a href="%s" target="_blank" rel="noopener noreferrer">Privacy Policy</a>.', 'indian-marketers-careers')),
                        esc_url($privacy_policy_url)
                    );
                    ?>
                </span>
            </label>
        </div>

        <!-- Submit Button & Loader -->
        <div class="im-form-submit-row">
            <button type="submit" class="im-btn im-btn-submit">
                <span class="im-btn-text"><?php esc_html_e('Submit Application', 'indian-marketers-careers'); ?></span>
                <span class="im-btn-spinner" style="display:none;" aria-hidden="true">
                    <svg class="im-spin" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10" stroke-opacity="0.25"></circle><path d="M12 2a10 10 0 0 1 10 10" stroke-linecap="round"></path></svg>
                </span>
            </button>
        </div>
    </form>
<?php endif; ?>
