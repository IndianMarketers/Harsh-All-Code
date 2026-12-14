<?php
/**
 * Technical SEO and Structured Data Coordinator
 *
 * Implements schema coordination with Rank Math and WP Job Manager:
 * - Prevents duplicate JobPosting structured data
 * - Suppresses schema on Careers archive page and closed/expired jobs
 * - Validates Schema.org employment types, dates, locations, and remote-job markup
 * - Never modifies or removes unrelated Rank Math schemas on other site pages
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_SEO {

    /**
     * Track whether Rank Math has already generated JobPosting schema for current request
     *
     * @var bool
     */
    private static $rank_math_has_job_schema = false;

    /**
     * Initialize SEO hooks
     */
    public static function init() {
        add_action('wp_head', array(__CLASS__, 'output_job_posting_schema'), 25);
        add_filter('rank_math/json_ld', array(__CLASS__, 'filter_rank_math_schema'), 99, 2);
    }

    /**
     * Coordinate with Rank Math SEO to avoid duplicate JobPosting schemas or stale schemas
     *
     * @param array $data Existing Rank Math schema entities
     * @param array $jsonld_context Context data
     * @return array
     */
    public static function filter_rank_math_schema($data, $jsonld_context) {
        // Scope strictly: do NOT touch schemas on blog posts, pages, or services
        if (!is_singular('job_listing')) {
            // Only strip JobPosting if inadvertently added on Careers archive page
            if (isset($data['JobPosting'])) {
                global $post;
                if (is_a($post, 'WP_Post') && (has_shortcode($post->post_content, 'im_careers') || is_page('careers'))) {
                    unset($data['JobPosting']);
                }
            }
            return $data;
        }

        $post_id = get_the_ID();
        $is_filled = (string) get_post_meta($post_id, '_filled', true) === '1';
        $expires = get_post_meta($post_id, '_job_expires', true);
        $is_expired = !empty($expires) && strtotime($expires) < strtotime(date('Y-m-d'));

        // If vacancy is closed or expired, remove JobPosting entity from Rank Math
        if ($is_filled || $is_expired) {
            if (isset($data['JobPosting'])) {
                unset($data['JobPosting']);
            }
        } elseif (isset($data['JobPosting'])) {
            self::$rank_math_has_job_schema = true;
        }

        return $data;
    }

    /**
     * Output clean JobPosting schema on active single jobs if not already handled
     */
    public static function output_job_posting_schema() {
        // Strictly scoped to single job_listing view
        if (!is_singular('job_listing')) {
            return;
        }

        $post_id = get_the_ID();
        $job = IM_Careers_Job_Query::get_normalized_job($post_id);

        if (!$job || !$job['is_active']) {
            // Signal search engines not to index closed or expired vacancies
            if ($job && ($job['is_filled'] || $job['is_expired'])) {
                echo '<meta name="robots" content="noindex, follow">' . "\n";
            }
            return;
        }

        // Avoid duplicate JobPosting schema if Rank Math is already outputting one
        if (self::$rank_math_has_job_schema) {
            return;
        }

        if (class_exists('RankMath') && function_exists('rank_math')) {
            $schemas = get_post_meta($post_id, 'rank_math_schema_JobPosting', true);
            if (!empty($schemas)) {
                return;
            }
        }

        // Validate Employment Type according to Schema.org standards
        $schema_emp_type = self::map_employment_type($job['employment_type']);

        // Construct standard schema.org JobPosting object
        $schema = array(
            '@context'           => 'https://schema.org',
            '@type'              => 'JobPosting',
            'title'              => $job['title'],
            'description'        => wp_strip_all_tags($job['content']),
            'datePosted'         => $job['raw_posted_date'],
            'hiringOrganization' => array(
                '@type'  => 'Organization',
                'name'   => $job['company_name'],
                'sameAs' => 'https://indianmarketers.in',
            ),
        );

        if (!empty($job['expires_date'])) {
            $schema['validThrough'] = date('c', strtotime($job['expires_date']));
        }

        if (!empty($schema_emp_type)) {
            $schema['employmentType'] = $schema_emp_type;
        }

        // Physical Location Handling
        if (!empty($job['location'])) {
            $schema['jobLocation'] = array(
                '@type'   => 'Place',
                'address' => array(
                    '@type'           => 'PostalAddress',
                    'addressLocality' => $job['location'],
                    'addressCountry'  => 'IN',
                ),
            );
        }

        // Remote Work Schema (Google Standards)
        if ($job['work_mode'] === 'Remote') {
            $schema['jobLocationType'] = 'TELECOMMUTE';
            $schema['applicantLocationRequirements'] = array(
                '@type' => 'Country',
                'name'  => 'India',
            );
        }

        echo "\n<!-- Indian Marketers Careers Structured Data -->\n";
        echo '<script type="application/ld+json">' . wp_json_encode($schema, JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT) . '</script>' . "\n";
    }

    /**
     * Map arbitrary employment type label to valid Schema.org enum
     *
     * @param string $type
     * @return string
     */
    public static function map_employment_type($type) {
        $normalized = strtolower(trim($type));

        if (strpos($normalized, 'full') !== false) {
            return 'FULL_TIME';
        } elseif (strpos($normalized, 'part') !== false) {
            return 'PART_TIME';
        } elseif (strpos($normalized, 'contract') !== false || strpos($normalized, 'freelance') !== false) {
            return 'CONTRACTOR';
        } elseif (strpos($normalized, 'intern') !== false) {
            return 'INTERN';
        } elseif (strpos($normalized, 'temp') !== false) {
            return 'TEMPORARY';
        }

        return !empty($type) ? 'OTHER' : '';
    }
}
