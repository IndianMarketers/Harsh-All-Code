<?php
/**
 * Template: Careers Page Listings
 *
 * Used by [im_careers] shortcode.
 *
 * @var array $jobs Array of normalized job listings
 */

if (!defined('ABSPATH')) {
    exit;
}
?>
<div class="im-careers-container">
    <!-- Hero Section -->
    <section class="im-careers-hero">
        <div class="im-hero-inner">
            <span class="im-hero-badge"><?php esc_html_e('We Are Hiring', 'indian-marketers-careers'); ?></span>
            <h1 class="im-hero-title"><?php esc_html_e('Build Your Career With Indian Marketers', 'indian-marketers-careers'); ?></h1>
            <p class="im-hero-subtitle"><?php esc_html_e('Join a team working at the intersection of creativity, technology and digital growth.', 'indian-marketers-careers'); ?></p>
            <a href="#im-openings" class="im-btn im-btn-primary">
                <?php esc_html_e('Explore Open Positions', 'indian-marketers-careers'); ?>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 13l5 5 5-5M7 6l5 5 5-5"/></svg>
            </a>
        </div>
    </section>

    <!-- Open Positions Section -->
    <section id="im-openings" class="im-openings-section">
        <div class="im-section-header">
            <h2 class="im-section-title"><?php esc_html_e('Current Openings', 'indian-marketers-careers'); ?></h2>
            <p class="im-section-desc">
                <?php
                if (!empty($jobs)) {
                    printf(
                        /* translators: %d: count of positions */
                        esc_html(_n('Explore %d active position and apply today.', 'Explore %d active positions and apply today.', count($jobs), 'indian-marketers-careers')),
                        count($jobs)
                    );
                } else {
                    esc_html_e('Opportunities at Indian Marketers', 'indian-marketers-careers');
                }
                ?>
            </p>
        </div>

        <?php if (!empty($jobs)) : ?>
            <div class="im-jobs-grid">
                <?php foreach ($jobs as $job) : ?>
                    <article class="im-job-card">
                        <div class="im-card-top">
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
                                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path><circle cx="12" cy="10" r="3"></circle></svg>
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
                        </div>
                        <div class="im-card-footer">
                            <a href="<?php echo esc_url($job['permalink']); ?>" class="im-btn im-btn-secondary">
                                <?php esc_html_e('View Details & Apply', 'indian-marketers-careers'); ?>
                                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                            </a>
                        </div>
                    </article>
                <?php endforeach; ?>
            </div>
        <?php else : ?>
            <div class="im-no-openings">
                <div class="im-no-openings-icon">
                    <svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path></svg>
                </div>
                <h3 class="im-no-openings-title"><?php esc_html_e('No Active Openings at Present', 'indian-marketers-careers'); ?></h3>
                <p class="im-no-openings-desc"><?php esc_html_e('We do not have any open vacancies right now, but our team is continuously growing. Please check back soon or connect with us on LinkedIn for future hiring announcements.', 'indian-marketers-careers'); ?></p>
            </div>
        <?php endif; ?>
    </section>
</div>
