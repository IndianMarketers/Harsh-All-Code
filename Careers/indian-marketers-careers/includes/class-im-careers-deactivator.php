<?php
/**
 * Plugin Deactivator
 *
 * Handles graceful deactivation without destroying user applications or stored files.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Deactivator {

    /**
     * Deactivate plugin
     */
    public static function deactivate() {
        // Flush rewrite rules
        flush_rewrite_rules();

        // Note: We deliberately do not delete application database records or
        // resume files during normal deactivation to prevent data loss.
    }
}
