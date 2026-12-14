<?php
/**
 * Frontend Careers Shortcode Handler
 *
 * Implements [im_careers] shortcode to display the hero section, active job listings
 * cards, or graceful empty state on the /careers/ page.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Shortcode {

    /**
     * Shortcode tag
     */
    const SHORTCODE_TAG = 'im_careers';

    /**
     * Initialize shortcode registration
     */
    public static function init() {
        add_shortcode(self::SHORTCODE_TAG, array(__CLASS__, 'render_shortcode'));
    }

    /**
     * Render Careers Page Shortcode
     *
     * @param array $atts
     * @return string
     */
    public static function render_shortcode($atts) {
        $atts = shortcode_atts(
            array(
                'limit'   => 50,
                'orderby' => 'date',
                'order'   => 'DESC',
            ),
            $atts,
            self::SHORTCODE_TAG
        );

        // Fetch active jobs from WP Job Manager
        $active_jobs = IM_Careers_Job_Query::get_active_jobs(array(
            'limit'   => (int) $atts['limit'],
            'orderby' => sanitize_key($atts['orderby']),
            'order'   => sanitize_key($atts['order']),
        ));

        // Enqueue assets
        IM_Careers_Assets::enqueue_frontend_assets();

        // Render template
        ob_start();
        $template_path = IM_CAREERS_PLUGIN_DIR . 'templates/careers-listings.php';

        if (file_exists($template_path)) {
            $jobs = $active_jobs;
            include $template_path;
        } else {
            self::render_fallback_listings($active_jobs);
        }

        return ob_get_clean();
    }

    /**
     * Fallback listings layout
     *
     * @param array $jobs
     */
    private static function render_fallback_listings($jobs) {
        ?>
        <div class="im-careers-container">
            <section class="im-careers-hero">
                <div class="im-hero-inner">
                    <span class="im-hero-badge"><?php esc_html_e('We Are Hiring', 'indian-marketers-careers'); ?></span>
                    <h1 class="im-hero-title"><?php esc_html_e('Build Your Career With Indian Marketers', 'indian-marketers-careers'); ?></h1>
                    <p class="im-hero-subtitle"><?php esc_html_e('Join a team working at the intersection of creativity, technology and digital growth.', 'indian-marketers-careers'); ?></p>
                    <a href="#im-openings" class="im-btn im-btn-primary"><?php esc_html_e('Explore Open Positions', 'indian-marketers-careers'); ?></a>
                </div>
            </section>

            <section id="im-openings" class="im-openings-section">
                <div class="im-section-header">
                    <h2 class="im-section-title"><?php esc_html_e('Current Openings', 'indian-marketers-careers'); ?></h2>
                    <p class="im-section-desc">
                        <?php
                        if (!empty($jobs)) {
                            printf(
                                /* translators: %d: count of positions */
                                esc_html(_n('Explore our %d open opportunity and find your next role.', 'Explore our %d open opportunities and find your next role.', count($jobs), 'indian-marketers-careers')),
                                count($jobs)
                            );
                        }
                        ?>
                    </p>
                </div>

                <?php if (!empty($jobs)) : ?>
                    <div class="im-jobs-grid">
                        <?php foreach ($jobs as $job) : ?>
                            <article class="im-job-card">
                                <div class="im-card-header">
                                    <h3 class="im-job-title">
                                        <a href="<?php echo esc_url($job['permalink']); ?>"><?php echo esc_html($job['title']); ?></a>
                                    </h3>
                                    <div class="im-job-tags">
                                        <?php if (!empty($job['employment_type'])) : ?>
                                            <span class="im-badge im-badge-type"><?php echo esc_html($job['employment_type']); ?></span>
                                        <?php endif; ?>
                                        <?php if (!empty($job['location'])) : ?>
                                            <span class="im-badge im-badge-location">
                                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>
                                                <?php echo esc_html($job['location']); ?>
                                            </span>
                                        <?php endif; ?>
                                        <?php if (!empty($job['work_mode'])) : ?>
                                            <span class="im-badge im-badge-mode"><?php echo esc_html($job['work_mode']); ?></span>
                                        <?php endif; ?>
                                    </div>
                                </div>
                                <?php if (!empty($job['short_description'])) : ?>
                                    <p class="im-job-excerpt"><?php echo esc_html($job['short_description']); ?></p>
                                <?php endif; ?>
                                <div class="im-card-footer">
                                    <a href="<?php echo esc_url($job['permalink']); ?>" class="im-btn im-btn-secondary">
                                        <?php esc_html_e('View Details & Apply', 'indian-marketers-careers'); ?>
                                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                                    </a>
                                </div>
                            </article>
                        <?php endforeach; ?>
                    </div>
                <?php else : ?>
                    <div class="im-no-openings">
                        <div class="im-no-openings-icon">
                            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path></svg>
                        </div>
                        <h3 class="im-no-openings-title"><?php esc_html_e('No Openings Right Now', 'indian-marketers-careers'); ?></h3>
                        <p class="im-no-openings-desc"><?php esc_html_e('We currently do not have any open vacancies, but we are always eager to connect with exceptional talent. Please check back soon or follow us on our social platforms for upcoming opportunities.', 'indian-marketers-careers'); ?></p>
                    </div>
                <?php endif; ?>
            </section>
        </div>
        <?php
    }
}
