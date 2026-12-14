<?php
/**
 * WP Job Manager Query and Validation Service
 *
 * Interfaces with WP Job Manager's job_listing post type to retrieve active vacancies
 * and perform strict server-side validation of job status.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Job_Query {

    /**
     * Get active jobs for public display
     *
     * @param array $args
     * @return array Array of normalized job objects
     */
    public static function get_active_jobs($args = array()) {
        $defaults = array(
            'limit'   => 50,
            'orderby' => 'date',
            'order'   => 'DESC',
        );

        $params = wp_parse_args($args, $defaults);

        $today = date('Y-m-d');

        // Query active published job listings
        $query_args = array(
            'post_type'              => 'job_listing',
            'post_status'            => 'publish',
            'posts_per_page'         => (int) $params['limit'],
            'orderby'                => $params['orderby'],
            'order'                  => $params['order'],
            'no_found_rows'          => true,
            'update_post_meta_cache' => true,
            'update_post_term_cache' => true,
            'meta_query'             => array(
                'relation' => 'AND',
                // Exclude filled positions
                array(
                    'relation' => 'OR',
                    array(
                        'key'     => '_filled',
                        'value'   => '1',
                        'compare' => '!=',
                    ),
                    array(
                        'key'     => '_filled',
                        'compare' => 'NOT EXISTS',
                    ),
                ),
                // Exclude expired positions
                array(
                    'relation' => 'OR',
                    array(
                        'key'     => '_job_expires',
                        'value'   => $today,
                        'compare' => '>=',
                        'type'    => 'DATE',
                    ),
                    array(
                        'key'     => '_job_expires',
                        'value'   => '',
                        'compare' => '=',
                    ),
                    array(
                        'key'     => '_job_expires',
                        'compare' => 'NOT EXISTS',
                    ),
                ),
            ),
        );

        $query = new WP_Query($query_args);
        $jobs = array();

        if ($query->have_posts()) {
            while ($query->have_posts()) {
                $query->the_post();
                $post_id = get_the_ID();
                $normalized = self::get_normalized_job($post_id);
                if ($normalized && $normalized['is_active']) {
                    $jobs[] = $normalized;
                }
            }
            wp_reset_postdata();
        }

        return $jobs;
    }

    /**
     * Normalize single job listing data
     *
     * @param int|WP_Post $post
     * @return array|null
     */
    public static function get_normalized_job($post) {
        $post = get_post($post);
        if (!$post || $post->post_type !== 'job_listing') {
            return null;
        }

        $post_id = $post->ID;

        // Employment type taxonomy
        $types = wp_get_post_terms($post_id, 'job_listing_type');
        $employment_type = !empty($types) && !is_wp_error($types) ? $types[0]->name : '';

        // Meta fields
        $location = get_post_meta($post_id, '_job_location', true);
        $filled = (string) get_post_meta($post_id, '_filled', true) === '1';
        $expires = get_post_meta($post_id, '_job_expires', true);
        $company_name = get_post_meta($post_id, '_company_name', true);
        if (empty($company_name)) {
            $company_name = 'Indian Marketers';
        }

        // Expiration check
        $today = date('Y-m-d');
        $is_expired = false;
        if (!empty($expires)) {
            $is_expired = strtotime($expires) < strtotime($today);
        }

        // Active status check
        $is_active = ($post->post_status === 'publish') && !$filled && !$is_expired && empty($post->post_password);

        // Work mode determination (Remote / On-site / Hybrid)
        $work_mode = self::determine_work_mode($post_id, $location);

        // Excerpt / Short description
        $excerpt = $post->post_excerpt;
        if (empty($excerpt)) {
            $raw_content = wp_strip_all_tags(strip_shortcodes($post->post_content));
            $excerpt = wp_trim_words($raw_content, 24, '...');
        }

        return array(
            'id'                => $post_id,
            'title'             => get_the_title($post_id),
            'permalink'         => get_permalink($post_id),
            'location'          => $location,
            'employment_type'   => $employment_type,
            'work_mode'         => $work_mode,
            'company_name'      => $company_name,
            'short_description' => $excerpt,
            'content'           => $post->post_content,
            'posted_date'       => get_the_date('M j, Y', $post_id),
            'raw_posted_date'   => get_the_date('c', $post_id),
            'expires_date'      => $expires,
            'is_filled'         => $filled,
            'is_expired'        => $is_expired,
            'is_active'         => $is_active,
        );
    }

    /**
     * Determine work mode from metadata or location
     *
     * @param int $post_id
     * @param string $location
     * @return string
     */
    private static function determine_work_mode($post_id, $location) {
        // Check dedicated custom meta if set
        $work_mode_meta = get_post_meta($post_id, '_job_work_mode', true);
        if (!empty($work_mode_meta)) {
            return sanitize_text_field($work_mode_meta);
        }

        // Inspect location string for common keywords
        $loc_lower = strtolower((string) $location);
        if (strpos($loc_lower, 'remote') !== false) {
            return 'Remote';
        } elseif (strpos($loc_lower, 'hybrid') !== false) {
            return 'Hybrid';
        } elseif (strpos($loc_lower, 'on-site') !== false || strpos($loc_lower, 'onsite') !== false || strpos($loc_lower, 'office') !== false) {
            return 'On-site';
        }

        return '';
    }

    /**
     * Server-side validation: verify if a job is currently eligible for applications
     *
     * @param int $job_id
     * @return array Status check result [ 'valid' => bool, 'message' => string, 'job' => array|null ]
     */
    public static function validate_job_for_application($job_id) {
        $job_id = (int) $job_id;
        if ($job_id <= 0) {
            return array(
                'valid'   => false,
                'message' => __('Invalid job identification.', 'indian-marketers-careers'),
                'job'     => null,
            );
        }

        $post = get_post($job_id);
        if (!$post || $post->post_type !== 'job_listing') {
            return array(
                'valid'   => false,
                'message' => __('The requested position does not exist.', 'indian-marketers-careers'),
                'job'     => null,
            );
        }

        if ($post->post_status !== 'publish') {
            return array(
                'valid'   => false,
                'message' => __('This vacancy is currently not publicly active.', 'indian-marketers-careers'),
                'job'     => null,
            );
        }

        if (!empty($post->post_password)) {
            return array(
                'valid'   => false,
                'message' => __('This job listing is protected.', 'indian-marketers-careers'),
                'job'     => null,
            );
        }

        $filled = (string) get_post_meta($job_id, '_filled', true) === '1';
        if ($filled) {
            return array(
                'valid'   => false,
                'message' => __('This position has already been filled.', 'indian-marketers-careers'),
                'job'     => null,
            );
        }

        $expires = get_post_meta($job_id, '_job_expires', true);
        if (!empty($expires) && strtotime($expires) < strtotime(date('Y-m-d'))) {
            return array(
                'valid'   => false,
                'message' => __('This job opening has expired and is no longer accepting submissions.', 'indian-marketers-careers'),
                'job'     => null,
            );
        }

        $job_data = self::get_normalized_job($post);

        return array(
            'valid'   => true,
            'message' => '',
            'job'     => $job_data,
        );
    }
}
