<?php
/**
 * Uninstall Handler for Indian Marketers Careers
 *
 * Ensures clean removal if requested, while guarding against accidental loss of
 * candidate resumes and application records.
 */

if (!defined('WP_UNINSTALL_PLUGIN')) {
    exit;
}

// By default, preserve candidate records and resumes to protect against data loss.
// Only delete database tables and stored files if explicitly requested via constant.
$delete_all_data = defined('IM_CAREERS_PURGE_DATA_ON_UNINSTALL') && IM_CAREERS_PURGE_DATA_ON_UNINSTALL === true;

if ($delete_all_data) {
    global $wpdb;

    $table_name = $wpdb->prefix . 'im_careers_applications';
    // Drop database table
    $wpdb->query("DROP TABLE IF EXISTS {$table_name}");

    // Delete options and transients
    delete_option('im_careers_db_version');
    delete_option('im_careers_settings');
    
    // Purge resume directory
    $upload_dir = wp_upload_dir();
    $resumes_dir = trailingslashit($upload_dir['basedir']) . 'im-careers-resumes';

    if (is_dir($resumes_dir)) {
        $files = glob($resumes_dir . '/*');
        if ($files) {
            foreach ($files as $file) {
                if (is_file($file)) {
                    @unlink($file);
                }
            }
        }
        @rmdir($resumes_dir);
    }
}
