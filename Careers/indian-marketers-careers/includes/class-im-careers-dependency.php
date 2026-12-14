<?php
/**
 * Dependency Checker and Environment Validator
 *
 * Verifies compatibility with WordPress, WP Job Manager, PHP version,
 * and server storage permissions.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Dependency {

    /**
     * Minimum required PHP version
     */
    const MIN_PHP_VERSION = '7.4';

    /**
     * Track dependency status
     *
     * @var bool
     */
    private static $is_wpjm_active = false;

    /**
     * Initialize dependency verification
     */
    public static function init() {
        self::check_dependencies();

        if (is_admin()) {
            add_action('admin_notices', array(__CLASS__, 'render_admin_notices'));
        }
    }

    /**
     * Evaluate system dependencies
     */
    public static function check_dependencies() {
        // Check if WP Job Manager function or class exists
        self::$is_wpjm_active = class_exists('WP_Job_Manager') || post_type_exists('job_listing') || defined('JOB_MANAGER_VERSION');
    }

    /**
     * Check if WP Job Manager is active
     *
     * @return bool
     */
    public static function is_wpjm_active() {
        return self::$is_wpjm_active || post_type_exists('job_listing');
    }

    /**
     * Verify PHP version compatibility
     *
     * @return bool
     */
    public static function is_php_compatible() {
        return version_compare(PHP_VERSION, self::MIN_PHP_VERSION, '>=');
    }

    /**
     * Check if secure upload directory is writable
     *
     * @return bool
     */
    public static function is_upload_dir_writable() {
        $upload_dir = wp_upload_dir();
        return wp_is_writable($upload_dir['basedir']);
    }

    /**
     * Render notices if requirements are missing
     */
    public static function render_admin_notices() {
        if (!current_user_can('activate_plugins')) {
            return;
        }

        if (!self::is_php_compatible()) {
            ?>
            <div class="notice notice-error">
                <p>
                    <strong><?php esc_html_e('Indian Marketers Careers:', 'indian-marketers-careers'); ?></strong>
                    <?php
                    printf(
                        /* translators: %s: Minimum PHP version */
                        esc_html__('This plugin requires PHP version %s or higher. Your server is running PHP %s.', 'indian-marketers-careers'),
                        self::MIN_PHP_VERSION,
                        PHP_VERSION
                    );
                    ?>
                </p>
            </div>
            <?php
        }

        if (!self::is_wpjm_active()) {
            ?>
            <div class="notice notice-warning is-dismissible">
                <p>
                    <strong><?php esc_html_e('Indian Marketers Careers Notice:', 'indian-marketers-careers'); ?></strong>
                    <?php esc_html_e('WP Job Manager was not detected. The Careers plugin utilizes WP Job Manager\'s job_listing post type to manage positions. Please ensure WP Job Manager is installed and activated.', 'indian-marketers-careers'); ?>
                </p>
            </div>
            <?php
        }
    }
}
