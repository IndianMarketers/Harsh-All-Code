<?php
/**
 * Database Management Class
 *
 * Handles persistent storage, querying, filtering, updates, and deletion
 * of candidate applications in the dedicated database table.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Database {

    /**
     * Get applications table name with prefix
     *
     * @return string
     */
    public static function get_table_name() {
        global $wpdb;
        return $wpdb->prefix . IM_CAREERS_TABLE_APPLICATIONS;
    }

    /**
     * Store new application
     *
     * @param array $data
     * @return int|false Insert ID on success, false on failure
     */
    public static function create_application($data) {
        global $wpdb;

        $table = self::get_table_name();

        $defaults = array(
            'job_id'               => 0,
            'job_title'            => '',
            'applicant_name'       => '',
            'mobile_number'        => '',
            'resume_filename'      => '',
            'resume_original_name' => '',
            'resume_file_path'     => '',
            'resume_mime'          => '',
            'resume_file_size'     => 0,
            'status'               => 'new',
            'email_status'         => 'pending',
            'email_error'          => null,
            'ip_address'           => sanitize_text_field($_SERVER['REMOTE_ADDR'] ?? ''),
            'user_agent'           => sanitize_text_field($_SERVER['HTTP_USER_AGENT'] ?? ''),
            'created_at'           => current_time('mysql'),
        );

        $record = wp_parse_args($data, $defaults);

        $inserted = $wpdb->insert(
            $table,
            array(
                'job_id'               => (int) $record['job_id'],
                'job_title'            => sanitize_text_field($record['job_title']),
                'applicant_name'       => sanitize_text_field($record['applicant_name']),
                'mobile_number'        => sanitize_text_field($record['mobile_number']),
                'resume_filename'      => sanitize_file_name($record['resume_filename']),
                'resume_original_name' => sanitize_text_field($record['resume_original_name']),
                'resume_file_path'     => sanitize_text_field($record['resume_file_path']),
                'resume_mime'          => sanitize_mime_type($record['resume_mime']),
                'resume_file_size'     => (int) $record['resume_file_size'],
                'status'               => sanitize_key($record['status']),
                'email_status'         => sanitize_key($record['email_status']),
                'email_error'          => !empty($record['email_error']) ? sanitize_textarea_field($record['email_error']) : null,
                'ip_address'           => $record['ip_address'],
                'user_agent'           => substr($record['user_agent'], 0, 500),
                'created_at'           => $record['created_at'],
            ),
            array(
                '%d', '%s', '%s', '%s', '%s', '%s', '%s', '%s', '%d', '%s', '%s', '%s', '%s', '%s', '%s'
            )
        );

        if ($inserted === false) {
            return false;
        }

        return $wpdb->insert_id;
    }

    /**
     * Retrieve single application by ID
     *
     * @param int $id
     * @return object|null
     */
    public static function get_application($id) {
        global $wpdb;

        $table = self::get_table_name();
        $query = $wpdb->prepare("SELECT * FROM {$table} WHERE id = %d", (int) $id);

        return $wpdb->get_row($query);
    }

    /**
     * Retrieve applications with optional pagination, filters, and search
     *
     * @param array $args
     * @return array
     */
    public static function get_applications($args = array()) {
        global $wpdb;

        $defaults = array(
            'limit'    => 20,
            'offset'   => 0,
            'orderby'  => 'created_at',
            'order'    => 'DESC',
            'status'   => '',
            'job_id'   => 0,
            'search'   => '',
        );

        $args = wp_parse_args($args, $defaults);
        $table = self::get_table_name();

        $where = array('1=1');
        $params = array();

        if (!empty($args['status'])) {
            $where[] = "status = %s";
            $params[] = sanitize_key($args['status']);
        }

        if (!empty($args['job_id'])) {
            $where[] = "job_id = %d";
            $params[] = (int) $args['job_id'];
        }

        if (!empty($args['search'])) {
            $like = '%' . $wpdb->esc_like(sanitize_text_field($args['search'])) . '%';
            $where[] = "(applicant_name LIKE %s OR mobile_number LIKE %s OR job_title LIKE %s)";
            $params[] = $like;
            $params[] = $like;
            $params[] = $like;
        }

        $where_clause = implode(' AND ', $where);

        $allowed_orderby = array('id', 'created_at', 'applicant_name', 'job_title', 'status', 'email_status');
        $orderby = in_array($args['orderby'], $allowed_orderby, true) ? $args['orderby'] : 'created_at';
        $order = strtoupper($args['order']) === 'ASC' ? 'ASC' : 'DESC';

        $query = "SELECT * FROM {$table} WHERE {$where_clause} ORDER BY {$orderby} {$order}";

        if ($args['limit'] > 0) {
            $query .= " LIMIT %d OFFSET %d";
            $params[] = (int) $args['limit'];
            $params[] = (int) $args['offset'];
        }

        if (!empty($params)) {
            $prepared = $wpdb->prepare($query, $params);
            return $wpdb->get_results($prepared);
        }

        return $wpdb->get_results($query);
    }

    /**
     * Get total count matching criteria
     *
     * @param array $args
     * @return int
     */
    public static function get_total_count($args = array()) {
        global $wpdb;

        $table = self::get_table_name();
        $where = array('1=1');
        $params = array();

        if (!empty($args['status'])) {
            $where[] = "status = %s";
            $params[] = sanitize_key($args['status']);
        }

        if (!empty($args['job_id'])) {
            $where[] = "job_id = %d";
            $params[] = (int) $args['job_id'];
        }

        if (!empty($args['search'])) {
            $like = '%' . $wpdb->esc_like(sanitize_text_field($args['search'])) . '%';
            $where[] = "(applicant_name LIKE %s OR mobile_number LIKE %s OR job_title LIKE %s)";
            $params[] = $like;
            $params[] = $like;
            $params[] = $like;
        }

        $where_clause = implode(' AND ', $where);
        $query = "SELECT COUNT(id) FROM {$table} WHERE {$where_clause}";

        if (!empty($params)) {
            return (int) $wpdb->get_var($wpdb->prepare($query, $params));
        }

        return (int) $wpdb->get_var($query);
    }

    /**
     * Get counts grouped by status
     *
     * @return array
     */
    public static function get_counts_by_status() {
        global $wpdb;

        $table = self::get_table_name();
        $query = "SELECT status, COUNT(*) as count FROM {$table} GROUP BY status";
        $results = $wpdb->get_results($query);

        $counts = array(
            'all'         => 0,
            'new'         => 0,
            'reviewed'    => 0,
            'shortlisted' => 0,
            'rejected'    => 0,
        );

        if ($results) {
            foreach ($results as $row) {
                if (isset($counts[$row->status])) {
                    $counts[$row->status] = (int) $row->count;
                }
                $counts['all'] += (int) $row->count;
            }
        }

        return $counts;
    }

    /**
     * Update application status
     *
     * @param int $id
     * @param string $status
     * @return bool
     */
    public static function update_status($id, $status) {
        global $wpdb;

        $allowed_statuses = array('new', 'reviewed', 'shortlisted', 'rejected');
        if (!in_array($status, $allowed_statuses, true)) {
            return false;
        }

        $table = self::get_table_name();
        $updated = $wpdb->update(
            $table,
            array('status' => $status),
            array('id' => (int) $id),
            array('%s'),
            array('%d')
        );

        return $updated !== false;
    }

    /**
     * Update email notification status
     *
     * @param int $id
     * @param string $email_status 'sent' or 'failed'
     * @param string|null $error
     * @return bool
     */
    public static function update_email_status($id, $email_status, $error = null) {
        global $wpdb;

        $table = self::get_table_name();
        $data = array(
            'email_status' => sanitize_key($email_status),
            'email_error'  => $error ? sanitize_textarea_field($error) : null,
        );

        $updated = $wpdb->update(
            $table,
            $data,
            array('id' => (int) $id),
            array('%s', '%s'),
            array('%d')
        );

        return $updated !== false;
    }

    /**
     * Delete application and optionally remove resume file from disk
     *
     * @param int $id
     * @param bool $delete_file
     * @return bool
     */
    public static function delete_application($id, $delete_file = true) {
        global $wpdb;

        $app = self::get_application($id);
        if (!$app) {
            return false;
        }

        if ($delete_file && !empty($app->resume_file_path) && file_exists($app->resume_file_path)) {
            @unlink($app->resume_file_path);
        }

        $table = self::get_table_name();
        $deleted = $wpdb->delete(
            $table,
            array('id' => (int) $id),
            array('%d')
        );

        return $deleted !== false;
    }

    /**
     * Get unique job list that has applications (for filtering)
     *
     * @return array
     */
    public static function get_unique_jobs_with_applications() {
        global $wpdb;

        $table = self::get_table_name();
        $query = "SELECT DISTINCT job_id, job_title FROM {$table} ORDER BY job_title ASC";
        return $wpdb->get_results($query);
    }
}
