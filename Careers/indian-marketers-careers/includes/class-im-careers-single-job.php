<?php
/**
 * Single Job Listing Presentation & WP Job Manager 2.4.12 Integration
 *
 * Implements clean single vacancy layout strictly scoped to job_listing post type:
 * - Unhooks WP Job Manager's default company display and apply button to avoid duplication
 * - Prevents duplicate H1 headings by respecting the theme's primary entry-title
 * - Displays the application form exactly once on active vacancies
 * - Displays a polite closed vacancy notice on filled or expired positions
 * - Keeps Hello Elementor header, footer, and navigation completely untouched
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Single_Job {

    /**
     * Initialize single job hooks
     */
    public static function init() {
        add_filter('the_content', array(__CLASS__, 'filter_job_content'), 20);
        add_action('wp', array(__CLASS__, 'suppress_default_wpjm_hooks'), 20);
    }

    /**
     * Unhook WP Job Manager's default components to prevent duplicate titles, company info, and apply buttons
     */
    public static function suppress_default_wpjm_hooks() {
        if (!is_singular('job_listing')) {
            return;
        }

        // 1. Unhook WP Job Manager company header & meta display
        remove_action('single_job_listing_start', 'job_listing_meta_display', 20);
        remove_action('single_job_listing_start', 'job_listing_company_display', 30);
        remove_action('single_job_listing_start', 'wp_job_manager_job_listing_company', 30);

        // 2. Unhook WP Job Manager default application button & actions
        remove_action('single_job_listing_end', 'job_manager_output_job_apply', 30);
        remove_action('single_job_listing_end', 'wp_job_manager_output_job_apply', 30);
        remove_action('single_job_listing_meta_end', 'wp_job_manager_output_job_actions');

        // 3. Remove WPJM post types the_content filter to avoid dual template wrapping
        if (class_exists('WP_Job_Manager_Post_Types')) {
            $wpjm_post_types = WP_Job_Manager_Post_Types::instance();
            remove_filter('the_content', array($wpjm_post_types, 'job_content'));
        }

        // 4. Suppress WPJM default structured data to avoid duplicate JobPosting schema
        remove_action('wp_head', array('WP_Job_Manager_Post_Types', 'job_listing_structured_data'));
        remove_action('wp_head', 'wpjm_job_listing_structured_data');
    }

    /**
     * Filter single job content to output Indian Marketers Careers layout
     *
     * @param string $content
     * @return string
     */
    public static function filter_job_content($content) {
        // Strict scoping: only single job_listing within main loop query
        if (!is_singular('job_listing') || !in_the_loop() || !is_main_query()) {
            return $content;
        }

        // Prevent recursion
        static $rendering = false;
        if ($rendering) {
            return $content;
        }
        $rendering = true;

        $post_id = get_the_ID();
        $job_data = IM_Careers_Job_Query::get_normalized_job($post_id);

        if (!$job_data) {
            $rendering = false;
            return $content;
        }

        $post = get_post($post_id);
        // Process raw post description cleanly without previous template pollution
        $raw_content = $post ? $post->post_content : '';
        $clean_description = wpautop(wptexturize(convert_chars(do_shortcode($raw_content))));

        // Enqueue frontend assets
        IM_Careers_Assets::enqueue_frontend_assets();

        ob_start();
        $template_file = IM_CAREERS_PLUGIN_DIR . 'templates/single-job.php';

        $job = $job_data;
        $description_html = $clean_description;

        if (file_exists($template_file)) {
            include $template_file;
        } else {
            self::render_fallback_single($job_data, $clean_description);
        }

        $output = ob_get_clean();
        $rendering = false;

        return $output;
    }

    /**
     * Fallback single job presentation
     *
     * @param array $job
     * @param string $description_html
     */
    private static function render_fallback_single($job, $description_html) {
        $careers_url = apply_filters('im_careers_page_url', home_url('/careers/'));
        ?>
        <div class="im-single-job-wrap">
            <nav class="im-job-breadcrumb" aria-label="<?php esc_attr_e('Careers Breadcrumb', 'indian-marketers-careers'); ?>">
                <a href="<?php echo esc_url($careers_url); ?>" class="im-back-link">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
                    <?php esc_html_e('Back to All Openings', 'indian-marketers-careers'); ?>
                </a>
            </nav>

            <div class="im-single-job-header">
                <div class="im-job-meta-row">
                    <?php if (!empty($job['employment_type'])) : ?>
                        <span class="im-badge im-badge-type"><?php echo esc_html($job['employment_type']); ?></span>
                    <?php endif; ?>

                    <?php if (!empty($job['location'])) : ?>
                        <span class="im-badge im-badge-location">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>
                            <?php echo esc_html($job['location']); ?>
                        </span>
                    <?php endif; ?>

                    <?php if (!empty($job['work_mode'])) : ?>
                        <span class="im-badge im-badge-mode"><?php echo esc_html($job['work_mode']); ?></span>
                    <?php endif; ?>

                    <span class="im-badge im-badge-date">
                        <?php
                        printf(
                            /* translators: %s: Posted date */
                            esc_html__('Posted %s', 'indian-marketers-careers'),
                            esc_html($job['posted_date'])
                        );
                        ?>
                    </span>
                </div>
            </div>

            <div class="im-single-job-body">
                <div class="im-job-description-content">
                    <?php echo wp_kses_post($description_html); ?>
                </div>

                <div id="im-apply" class="im-job-application-section">
                    <?php if ($job['is_active']) : ?>
                        <div class="im-apply-box">
                            <div class="im-apply-header">
                                <h2 class="im-apply-title"><?php esc_html_e('Apply For This Position', 'indian-marketers-careers'); ?></h2>
                                <p class="im-apply-subtitle"><?php esc_html_e('Submit your details and resume below. Direct application without account creation.', 'indian-marketers-careers'); ?></p>
                            </div>
                            <?php
                            $form_template = IM_CAREERS_PLUGIN_DIR . 'templates/application-form.php';
                            if (file_exists($form_template)) {
                                include $form_template;
                            }
                            ?>
                        </div>
                    <?php else : ?>
                        <div class="im-job-closed-notice">
                            <div class="im-closed-icon">
                                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"></line></svg>
                            </div>
                            <div class="im-closed-content">
                                <h3><?php esc_html_e('This Vacancy is Closed', 'indian-marketers-careers'); ?></h3>
                                <p><?php esc_html_e('This position has been filled or is no longer accepting new submissions. Please view our active listings for other opportunities.', 'indian-marketers-careers'); ?></p>
                                <a href="<?php echo esc_url($careers_url); ?>" class="im-btn im-btn-secondary"><?php esc_html_e('View Active Openings', 'indian-marketers-careers'); ?></a>
                            </div>
                        </div>
                    <?php endif; ?>
                </div>
            </div>
        </div>
        <?php
    }
}
