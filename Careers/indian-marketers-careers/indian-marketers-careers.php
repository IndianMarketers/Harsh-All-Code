<?php
/**
 * Plugin Name: Indian Marketers Careers
 * Plugin URI: https://indianmarketers.in
 * Description: Professional Careers and candidate application management system for Indian Marketers, seamlessly integrated with WP Job Manager.
 * Version: 1.0.0
 * Author: Indian Marketers
 * Author URI: https://indianmarketers.in
 * Text Domain: indian-marketers-careers
 * Domain Path: /languages
 * Requires at least: 5.8
 * Requires PHP: 7.4
 * License: Proprietary
 * License URI: https://indianmarketers.in
 */

if (!defined('ABSPATH')) {
    exit; // Exit if accessed directly.
}

// Plugin constants
define('IM_CAREERS_VERSION', '1.0.0');
define('IM_CAREERS_PLUGIN_FILE', __FILE__);
define('IM_CAREERS_PLUGIN_DIR', plugin_dir_path(__FILE__));
define('IM_CAREERS_PLUGIN_URL', plugin_dir_url(__FILE__));
define('IM_CAREERS_NOTIFICATION_EMAIL', 'marketing@indianmarketers.in');
define('IM_CAREERS_TABLE_APPLICATIONS', 'im_careers_applications');
define('IM_CAREERS_MAX_UPLOAD_SIZE', 5 * 1024 * 1024); // 5 MB

/**
 * Autoload / require plugin core files
 */
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-dependency.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-activator.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-deactivator.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-database.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-job-query.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-file-uploader.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-mailer.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-form-handler.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-shortcode.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-single-job.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-resume-controller.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-admin.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-seo.php';
require_once IM_CAREERS_PLUGIN_DIR . 'includes/class-im-careers-assets.php';

/**
 * Activation & Deactivation hooks
 */
register_activation_hook(__FILE__, array('IM_Careers_Activator', 'activate'));
register_deactivation_hook(__FILE__, array('IM_Careers_Deactivator', 'deactivate'));

/**
 * Main Plugin Orchestration Class
 */
final class Indian_Marketers_Careers {

    /**
     * Singleton instance
     *
     * @var Indian_Marketers_Careers|null
     */
    private static $instance = null;

    /**
     * Get singleton instance
     *
     * @return Indian_Marketers_Careers
     */
    public static function get_instance() {
        if (null === self::$instance) {
            self::$instance = new self();
        }
        return self::$instance;
    }

    /**
     * Constructor
     */
    private function __construct() {
        $this->init_hooks();
    }

    /**
     * Initialize WordPress hooks
     */
    private function init_hooks() {
        add_action('plugins_loaded', array($this, 'init_plugin'));
        add_action('init', array($this, 'load_textdomain'));
    }

    /**
     * Load localization domain
     */
    public function load_textdomain() {
        load_plugin_textdomain(
            'indian-marketers-careers',
            false,
            dirname(plugin_basename(__FILE__)) . '/languages/'
        );
    }

    /**
     * Initialize all plugin subsystems after plugins are loaded
     */
    public function init_plugin() {
        // Run dependency checks
        IM_Careers_Dependency::init();

        // Initialize submodules
        IM_Careers_Assets::init();
        IM_Careers_Shortcode::init();
        IM_Careers_Single_Job::init();
        IM_Careers_Form_Handler::init();
        IM_Careers_Resume_Controller::init();
        IM_Careers_SEO::init();

        if (is_admin()) {
            IM_Careers_Admin::init();
        }
    }
}

// Bootstrap plugin
Indian_Marketers_Careers::get_instance();
