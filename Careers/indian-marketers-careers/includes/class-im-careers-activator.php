<?php
/**
 * Plugin Activator
 *
 * Runs upon plugin activation: creates custom database tables and registers rewrite rules.
 * Does NOT create a public resume directory inside uploads.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Activator {

    /**
     * Database schema version
     */
    const DB_VERSION = '1.0.1';

    /**
     * Activate the plugin
     */
    public static function activate() {
        self::create_tables();
        
        update_option('im_careers_db_version', self::DB_VERSION);

        // Flush rewrite rules
        flush_rewrite_rules();
    }

    /**
     * Create application tracking database table
     */
    public static function create_tables() {
        global $wpdb;

        $table_name = $wpdb->prefix . IM_CAREERS_TABLE_APPLICATIONS;
        $charset_collate = $wpdb->get_charset_collate();

        $sql = "CREATE TABLE {$table_name} (
            id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
            job_id bigint(20) unsigned NOT NULL,
            job_title varchar(255) NOT NULL,
            applicant_name varchar(150) NOT NULL,
            mobile_number varchar(30) NOT NULL,
            resume_filename varchar(255) NOT NULL,
            resume_original_name varchar(255) NOT NULL,
            resume_file_path text NOT NULL,
            resume_mime varchar(100) NOT NULL,
            resume_file_size bigint(20) unsigned NOT NULL,
            status varchar(50) NOT NULL DEFAULT 'new',
            email_status varchar(50) NOT NULL DEFAULT 'pending',
            email_error text DEFAULT NULL,
            ip_address varchar(45) DEFAULT NULL,
            user_agent text DEFAULT NULL,
            created_at datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY  (id),
            KEY job_id (job_id),
            KEY status (status),
            KEY email_status (email_status)
        ) {$charset_collate};";

        require_once ABSPATH . 'wp-admin/includes/upgrade.php';
        dbDelta($sql);
    }
}
