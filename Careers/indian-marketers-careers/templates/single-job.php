<?php
/**
 * Template: Single Job Listing
 *
 * Scoped strictly to WP Job Manager's job_listing post type.
 * Respects theme's primary H1 entry-title to prevent duplicate headings.
 *
 * @var array  $job Normalized job array
 * @var string $description_html Formatted job description
 */

if (!defined('ABSPATH')) {
    exit;
}

$careers_url = apply_filters('im_careers_page_url', home_url('/careers/'));
?>
<div class="im-single-job-wrap">
    <!-- Breadcrumb / Back Link -->
    <nav class="im-job-breadcrumb" aria-label="<?php esc_attr_e('Careers Breadcrumb', 'indian-marketers-careers'); ?>">
        <a href="<?php echo esc_url($careers_url); ?>" class="im-back-link">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
            <?php esc_html_e('Back to All Openings', 'indian-marketers-careers'); ?>
        </a>
    </nav>

    <!-- Optional Title Override (Only if theme does not render entry-title) -->
    <?php if (apply_filters('im_careers_show_single_job_h1', false)) : ?>
        <h1 class="im-single-job-title"><?php echo esc_html($job['title']); ?></h1>
    <?php endif; ?>

    <!-- Job Meta Badges -->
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

    <!-- Job Body & Application Section -->
    <div class="im-single-job-body">
        <div class="im-job-description-content">
            <?php echo wp_kses_post($description_html); ?>
        </div>

        <section id="im-apply" class="im-job-application-section">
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
                        <p><?php esc_html_e('This role has been filled or is no longer accepting new submissions. Please view our active listings to find other suitable opportunities.', 'indian-marketers-careers'); ?></p>
                        <a href="<?php echo esc_url($careers_url); ?>" class="im-btn im-btn-secondary"><?php esc_html_e('View Active Openings', 'indian-marketers-careers'); ?></a>
                    </div>
                </div>
            <?php endif; ?>
        </section>
    </div>
</div>
