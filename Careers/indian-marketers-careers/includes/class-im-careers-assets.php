<?php
/**
 * Asset Manager
 *
 * Enqueues CSS and JavaScript conditionally on relevant pages to maintain peak performance,
 * full compatibility with LiteSpeed Cache, and zero conflicts with Hello Elementor.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Assets {

    /**
     * Track frontend asset enqueuing state
     *
     * @var bool
     */
    private static $frontend_enqueued = false;

    /**
     * Initialize asset hooks
     */
    public static function init() {
        add_action('wp_enqueue_scripts', array(__CLASS__, 'register_frontend_assets'));
    }

    /**
     * Register frontend assets
     */
    public static function register_frontend_assets() {
        wp_register_style(
            'im-careers-frontend',
            IM_CAREERS_PLUGIN_URL . 'assets/css/frontend.css',
            array(),
            IM_CAREERS_VERSION
        );

        wp_register_script(
            'im-careers-frontend',
            IM_CAREERS_PLUGIN_URL . 'assets/js/frontend.js',
            array(),
            IM_CAREERS_VERSION,
            true
        );

        wp_localize_script('im-careers-frontend', 'imCareersData', array(
            'ajaxUrl'     => admin_url('admin-ajax.php'),
            'nonce'       => wp_create_nonce('im_careers_apply_action'),
            'maxFileSize' => IM_CAREERS_MAX_UPLOAD_SIZE,
            'strings'     => array(
                'submitting'     => __('Submitting application...', 'indian-marketers-careers'),
                'submitBtn'      => __('Submit Application', 'indian-marketers-careers'),
                'fileTooLarge'   => __('Selected file exceeds the 5 MB limit.', 'indian-marketers-careers'),
                'invalidFileType'=> __('Please select a valid PDF or DOCX file.', 'indian-marketers-careers'),
                'invalidPhone'   => __('Please enter a valid mobile number (10-15 digits).', 'indian-marketers-careers'),
                'requiredFields' => __('Please fill in all required fields.', 'indian-marketers-careers'),
                'serverError'    => __('An unexpected error occurred. Please try again.', 'indian-marketers-careers'),
            ),
        ));

        // Auto-enqueue on single job listing
        if (is_singular('job_listing')) {
            self::enqueue_frontend_assets();
        }

        // Auto-enqueue if global post content contains shortcode
        global $post;
        if (is_a($post, 'WP_Post') && has_shortcode($post->post_content, 'im_careers')) {
            self::enqueue_frontend_assets();
        }
    }

    /**
     * Explicitly enqueue frontend assets (called by shortcode or single job)
     */
    public static function enqueue_frontend_assets() {
        if (!self::$frontend_enqueued) {
            wp_enqueue_style('im-careers-frontend');
            wp_enqueue_script('im-careers-frontend');
            self::$frontend_enqueued = true;
        }
    }

    /**
     * Enqueue administrative assets
     */
    public static function enqueue_admin_assets() {
        wp_enqueue_style(
            'im-careers-admin',
            IM_CAREERS_PLUGIN_URL . 'assets/css/admin.css',
            array(),
            IM_CAREERS_VERSION
        );

        wp_enqueue_script(
            'im-careers-admin',
            IM_CAREERS_PLUGIN_URL . 'assets/js/admin.js',
            array('jquery'),
            IM_CAREERS_VERSION,
            true
        );

        wp_localize_script('im-careers-admin', 'imCareersAdmin', array(
            'ajaxUrl' => admin_url('admin-ajax.php'),
            'nonce'   => wp_create_nonce('im_careers_admin_nonce'),
            'strings' => array(
                'updating' => __('Updating...', 'indian-marketers-careers'),
                'updated'  => __('Updated', 'indian-marketers-careers'),
                'error'    => __('Update failed', 'indian-marketers-careers'),
            ),
        ));
    }
}
