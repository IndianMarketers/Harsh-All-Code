<?php
/**
 * Admin Application Management Dashboard
 *
 * Implements the administrative interface for Indian Marketers recruitment team:
 * candidate review, status management, secure resume access, CSV export, and email retries.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Admin {

    /**
     * Menu slug
     */
    const MENU_SLUG = 'im-careers-applications';

    /**
     * Initialize admin hooks
     */
    public static function init() {
        add_action('admin_menu', array(__CLASS__, 'register_admin_menu'));
        add_action('admin_init', array(__CLASS__, 'handle_admin_actions'));
        add_action('wp_ajax_im_careers_update_status', array(__CLASS__, 'ajax_update_status'));
    }

    /**
     * Register Admin Menus
     */
    public static function register_admin_menu() {
        // Compute unread/new application count badge
        $counts = IM_Careers_Database::get_counts_by_status();
        $new_count = $counts['new'] ?? 0;
        $badge = $new_count > 0 ? sprintf(' <span class="update-plugins count-%d"><span class="plugin-count">%d</span></span>', $new_count, $new_count) : '';

        // Dedicated top-level recruitment menu
        add_menu_page(
            __('Careers Applications', 'indian-marketers-careers'),
            __('Careers', 'indian-marketers-careers') . $badge,
            'edit_job_listings',
            self::MENU_SLUG,
            array(__CLASS__, 'render_admin_page'),
            'dashicons-id-alt',
            26
        );

        // Submenu under WP Job Manager if present
        if (post_type_exists('job_listing')) {
            add_submenu_page(
                'edit.php?post_type=job_listing',
                __('Applications', 'indian-marketers-careers'),
                __('Applications', 'indian-marketers-careers') . $badge,
                'edit_job_listings',
                self::MENU_SLUG,
                array(__CLASS__, 'render_admin_page')
            );
        }
    }

    /**
     * Handle actions: delete, status change, resend email, CSV export
     */
    public static function handle_admin_actions() {
        if (!isset($_GET['page']) || $_GET['page'] !== self::MENU_SLUG) {
            return;
        }

        if (!current_user_can('edit_job_listings') && !current_user_can('manage_options')) {
            return;
        }

        // CSV Export Action
        if (isset($_GET['im_action']) && $_GET['im_action'] === 'export_csv') {
            check_admin_referer('im_careers_export_csv', '_wpnonce');
            self::export_applications_csv();
            exit;
        }

        // Single Delete Action
        if (isset($_GET['im_action']) && $_GET['im_action'] === 'delete') {
            $id = isset($_GET['id']) ? (int) $_GET['id'] : 0;
            check_admin_referer('im_careers_delete_' . $id, '_wpnonce');

            if ($id > 0) {
                IM_Careers_Database::delete_application($id, true);
                wp_safe_redirect(add_query_arg(array('page' => self::MENU_SLUG, 'im_notice' => 'deleted'), admin_url('admin.php')));
                exit;
            }
        }

        // Single Resend Email Action
        if (isset($_GET['im_action']) && $_GET['im_action'] === 'resend_email') {
            $id = isset($_GET['id']) ? (int) $_GET['id'] : 0;
            check_admin_referer('im_careers_resend_' . $id, '_wpnonce');

            if ($id > 0) {
                $res = IM_Careers_Mailer::send_application_notification($id);
                $status = $res['success'] ? 'email_sent' : 'email_failed';
                wp_safe_redirect(add_query_arg(array('page' => self::MENU_SLUG, 'im_notice' => $status), admin_url('admin.php')));
                exit;
            }
        }

        // Bulk Actions
        if (isset($_POST['im_bulk_action']) && !empty($_POST['application_ids']) && is_array($_POST['application_ids'])) {
            check_admin_referer('im_careers_bulk_action', '_wpnonce');

            $action = sanitize_key($_POST['im_bulk_action']);
            $ids = array_map('intval', $_POST['application_ids']);

            if ($action === 'delete') {
                foreach ($ids as $id) {
                    IM_Careers_Database::delete_application($id, true);
                }
                wp_safe_redirect(add_query_arg(array('page' => self::MENU_SLUG, 'im_notice' => 'bulk_deleted'), admin_url('admin.php')));
                exit;
            } elseif (in_array($action, array('new', 'reviewed', 'shortlisted', 'rejected'), true)) {
                foreach ($ids as $id) {
                    IM_Careers_Database::update_status($id, $action);
                }
                wp_safe_redirect(add_query_arg(array('page' => self::MENU_SLUG, 'im_notice' => 'status_updated'), admin_url('admin.php')));
                exit;
            }
        }
    }

    /**
     * AJAX quick status updater
     */
    public static function ajax_update_status() {
        check_ajax_referer('im_careers_admin_nonce', 'nonce');

        if (!current_user_can('edit_job_listings') && !current_user_can('manage_options')) {
            wp_send_json_error(array('message' => __('Unauthorized access.', 'indian-marketers-careers')));
        }

        $id = isset($_POST['id']) ? (int) $_POST['id'] : 0;
        $status = isset($_POST['status']) ? sanitize_key($_POST['status']) : '';

        if ($id > 0 && !empty($status)) {
            $updated = IM_Careers_Database::update_status($id, $status);
            if ($updated) {
                wp_send_json_success(array('status' => $status));
            }
        }

        wp_send_json_error(array('message' => __('Update failed.', 'indian-marketers-careers')));
    }

    /**
     * Export applications metadata as CSV (without raw file paths)
     */
    private static function export_applications_csv() {
        $filter_job = isset($_GET['job_id']) ? (int) $_GET['job_id'] : 0;
        $filter_status = isset($_GET['status']) ? sanitize_key($_GET['status']) : '';

        $applications = IM_Careers_Database::get_applications(array(
            'limit'   => 0, // All
            'job_id'  => $filter_job,
            'status'  => $filter_status,
            'orderby' => 'created_at',
            'order'   => 'DESC',
        ));

        $filename = 'indian-marketers-applications-' . date('Y-m-d-His') . '.csv';

        header('Content-Type: text/csv; charset=UTF-8');
        header('Content-Disposition: attachment; filename="' . $filename . '"');
        header('Pragma: no-cache');
        header('Expires: 0');

        $output = fopen('php://output', 'w');

        // UTF-8 BOM for Excel compatibility
        fprintf($output, chr(0xEF) . chr(0xBB) . chr(0xBF));

        // CSV Header
        fputcsv($output, array(
            'Ref ID',
            'Job Title',
            'Applicant Name',
            'Mobile Number',
            'Resume Filename',
            'File Size',
            'Application Status',
            'Email Notification Status',
            'Submission Date',
        ));

        if (!empty($applications)) {
            foreach ($applications as $app) {
                fputcsv($output, array(
                    '#IMC-' . str_pad($app->id, 5, '0', STR_PAD_LEFT),
                    $app->job_title,
                    $app->applicant_name,
                    $app->mobile_number,
                    $app->resume_original_name,
                    size_format($app->resume_file_size, 2),
                    ucfirst($app->status),
                    ucfirst($app->email_status),
                    $app->created_at,
                ));
            }
        }

        fclose($output);
        exit;
    }

    /**
     * Render the admin applications view
     */
    public static function render_admin_page() {
        $counts = IM_Careers_Database::get_counts_by_status();

        $current_status = isset($_GET['status']) ? sanitize_key($_GET['status']) : '';
        $current_job = isset($_GET['job_id']) ? (int) $_GET['job_id'] : 0;
        $search = isset($_GET['s']) ? sanitize_text_field($_GET['s']) : '';
        $paged = isset($_GET['paged']) ? max(1, (int) $_GET['paged']) : 1;
        $per_page = 20;
        $offset = ($paged - 1) * $per_page;

        $applications = IM_Careers_Database::get_applications(array(
            'limit'   => $per_page,
            'offset'  => $offset,
            'status'  => $current_status,
            'job_id'  => $current_job,
            'search'  => $search,
            'orderby' => 'created_at',
            'order'   => 'DESC',
        ));

        $total_items = IM_Careers_Database::get_total_count(array(
            'status' => $current_status,
            'job_id' => $current_job,
            'search' => $search,
        ));

        $total_pages = ceil($total_items / $per_page);
        $unique_jobs = IM_Careers_Database::get_unique_jobs_with_applications();

        // Enqueue admin assets
        IM_Careers_Assets::enqueue_admin_assets();
        ?>
        <div class="wrap im-admin-wrap">
            <h1 class="wp-heading-inline"><?php esc_html_e('Careers Applications', 'indian-marketers-careers'); ?></h1>

            <a href="<?php echo esc_url(wp_nonce_url(add_query_arg(array('im_action' => 'export_csv', 'job_id' => $current_job, 'status' => $current_status)), 'im_careers_export_csv')); ?>" class="page-title-action">
                <?php esc_html_e('Export CSV', 'indian-marketers-careers'); ?>
            </a>

            <?php
            $storage_status = IM_Careers_File_Uploader::verify_storage_security();
            if ($storage_status['secure']) :
            ?>
                <div class="im-storage-badge im-storage-outside">
                    <span class="dashicons dashicons-shield"></span>
                    <strong><?php esc_html_e('Verified Private Storage Active:', 'indian-marketers-careers'); ?></strong>
                    <?php
                    printf(
                        /* translators: %s: Directory path */
                        esc_html__('Resumes are securely stored outside the public document root at: %s', 'indian-marketers-careers'),
                        '<code>' . esc_html($storage_status['path']) . '</code>'
                    );
                    ?>
                </div>
            <?php else : ?>
                <div class="notice notice-error im-storage-admin-warning">
                    <p>
                        <span class="dashicons dashicons-warning" style="color:#d63638;vertical-align:text-top;"></span>
                        <strong><?php esc_html_e('Action Required — Candidate Submissions Paused:', 'indian-marketers-careers'); ?></strong>
                        <?php echo esc_html($storage_status['reason']); ?>
                    </p>
                    <p style="margin-top:6px;font-size:12px;">
                        <?php esc_html_e('To enable candidate applications, define a private directory outside your web server document root in your wp-config.php file:', 'indian-marketers-careers'); ?><br>
                        <code>define('IM_CAREERS_RESUMES_DIR', '/path/outside/document_root/resumes');</code>
                    </p>
                </div>
            <?php endif; ?>

            <?php self::render_admin_notices(); ?>

            <!-- Status Navigation Tabs -->
            <ul class="subsubsub">
                <li><a href="<?php echo esc_url(admin_url('admin.php?page=' . self::MENU_SLUG)); ?>" class="<?php echo empty($current_status) ? 'current' : ''; ?>"><?php esc_html_e('All', 'indian-marketers-careers'); ?> <span class="count">(<?php echo esc_html($counts['all']); ?>)</span></a> |</li>
                <li><a href="<?php echo esc_url(admin_url('admin.php?page=' . self::MENU_SLUG . '&status=new')); ?>" class="<?php echo $current_status === 'new' ? 'current' : ''; ?>"><?php esc_html_e('New', 'indian-marketers-careers'); ?> <span class="count">(<?php echo esc_html($counts['new']); ?>)</span></a> |</li>
                <li><a href="<?php echo esc_url(admin_url('admin.php?page=' . self::MENU_SLUG . '&status=reviewed')); ?>" class="<?php echo $current_status === 'reviewed' ? 'current' : ''; ?>"><?php esc_html_e('Reviewed', 'indian-marketers-careers'); ?> <span class="count">(<?php echo esc_html($counts['reviewed']); ?>)</span></a> |</li>
                <li><a href="<?php echo esc_url(admin_url('admin.php?page=' . self::MENU_SLUG . '&status=shortlisted')); ?>" class="<?php echo $current_status === 'shortlisted' ? 'current' : ''; ?>"><?php esc_html_e('Shortlisted', 'indian-marketers-careers'); ?> <span class="count">(<?php echo esc_html($counts['shortlisted']); ?>)</span></a> |</li>
                <li><a href="<?php echo esc_url(admin_url('admin.php?page=' . self::MENU_SLUG . '&status=rejected')); ?>" class="<?php echo $current_status === 'rejected' ? 'current' : ''; ?>"><?php esc_html_e('Rejected', 'indian-marketers-careers'); ?> <span class="count">(<?php echo esc_html($counts['rejected']); ?>)</span></a></li>
            </ul>

            <!-- Filter & Search Bar -->
            <form method="get" class="im-admin-filter-bar">
                <input type="hidden" name="page" value="<?php echo esc_attr(self::MENU_SLUG); ?>" />
                <?php if (!empty($current_status)) : ?>
                    <input type="hidden" name="status" value="<?php echo esc_attr($current_status); ?>" />
                <?php endif; ?>

                <div class="alignleft actions">
                    <select name="job_id">
                        <option value="0"><?php esc_html_e('All Positions', 'indian-marketers-careers'); ?></option>
                        <?php foreach ($unique_jobs as $ujob) : ?>
                            <option value="<?php echo esc_attr($ujob->job_id); ?>" <?php selected($current_job, $ujob->job_id); ?>>
                                <?php echo esc_html($ujob->job_title); ?>
                            </option>
                        <?php endforeach; ?>
                    </select>
                    <input type="submit" class="button" value="<?php esc_attr_e('Filter by Position', 'indian-marketers-careers'); ?>" />
                </div>

                <p class="search-box">
                    <label class="screen-reader-text" for="im-search-input"><?php esc_html_e('Search Applications:', 'indian-marketers-careers'); ?></label>
                    <input type="search" id="im-search-input" name="s" value="<?php echo esc_attr($search); ?>" placeholder="<?php esc_attr_e('Name, phone or job...', 'indian-marketers-careers'); ?>" />
                    <input type="submit" id="search-submit" class="button" value="<?php esc_attr_e('Search', 'indian-marketers-careers'); ?>" />
                </p>
            </form>

            <!-- Applications Table Form -->
            <form method="post" id="im-careers-bulk-form">
                <?php wp_nonce_field('im_careers_bulk_action', '_wpnonce'); ?>

                <div class="tablenav top">
                    <div class="alignleft actions bulkactions">
                        <select name="im_bulk_action">
                            <option value=""><?php esc_html_e('Bulk Actions', 'indian-marketers-careers'); ?></option>
                            <option value="reviewed"><?php esc_html_e('Mark as Reviewed', 'indian-marketers-careers'); ?></option>
                            <option value="shortlisted"><?php esc_html_e('Mark as Shortlisted', 'indian-marketers-careers'); ?></option>
                            <option value="rejected"><?php esc_html_e('Mark as Rejected', 'indian-marketers-careers'); ?></option>
                            <option value="delete"><?php esc_html_e('Delete Permanently', 'indian-marketers-careers'); ?></option>
                        </select>
                        <input type="submit" class="button action" value="<?php esc_attr_e('Apply', 'indian-marketers-careers'); ?>" />
                    </div>

                    <div class="tablenav-pages">
                        <span class="displaying-num"><?php printf(esc_html(_n('%s item', '%s items', $total_items, 'indian-marketers-careers')), number_format_i18n($total_items)); ?></span>
                        <?php if ($total_pages > 1) : ?>
                            <span class="pagination-links">
                                <?php
                                echo paginate_links(array(
                                    'base'      => add_query_arg('paged', '%#%'),
                                    'format'    => '',
                                    'prev_text' => '&laquo;',
                                    'next_text' => '&raquo;',
                                    'total'     => $total_pages,
                                    'current'   => $paged,
                                ));
                                ?>
                            </span>
                        <?php endif; ?>
                    </div>
                </div>

                <table class="wp-list-table widefat fixed striped table-view-list im-applications-table">
                    <thead>
                        <tr>
                            <td class="manage-column column-cb check-column"><input type="checkbox" id="cb-select-all" /></td>
                            <th scope="col" class="manage-column column-ref" style="width: 100px;"><?php esc_html_e('Ref ID', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-candidate"><?php esc_html_e('Applicant', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-job"><?php esc_html_e('Position', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-status" style="width: 140px;"><?php esc_html_e('Status', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-email" style="width: 130px;"><?php esc_html_e('Notification', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-resume" style="width: 130px;"><?php esc_html_e('Resume', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-date" style="width: 140px;"><?php esc_html_e('Date', 'indian-marketers-careers'); ?></th>
                            <th scope="col" class="manage-column column-actions" style="width: 80px;"><?php esc_html_e('Actions', 'indian-marketers-careers'); ?></th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php if (!empty($applications)) : ?>
                            <?php foreach ($applications as $app) :
                                $ref_id = '#IMC-' . str_pad($app->id, 5, '0', STR_PAD_LEFT);
                                $download_url = IM_Careers_Resume_Controller::get_download_url($app->id);
                                $delete_url = wp_nonce_url(admin_url('admin.php?page=' . self::MENU_SLUG . '&im_action=delete&id=' . $app->id), 'im_careers_delete_' . $app->id);
                                $resend_url = wp_nonce_url(admin_url('admin.php?page=' . self::MENU_SLUG . '&im_action=resend_email&id=' . $app->id), 'im_careers_resend_' . $app->id);
                            ?>
                                <tr>
                                    <th scope="row" class="check-column">
                                        <input type="checkbox" name="application_ids[]" value="<?php echo esc_attr($app->id); ?>" />
                                    </th>
                                    <td class="column-ref">
                                        <strong><?php echo esc_html($ref_id); ?></strong>
                                    </td>
                                    <td class="column-candidate">
                                        <div class="im-applicant-name"><strong><?php echo esc_html($app->applicant_name); ?></strong></div>
                                        <div class="im-applicant-phone">
                                            <a href="tel:<?php echo esc_attr($app->mobile_number); ?>"><?php echo esc_html($app->mobile_number); ?></a>
                                        </div>
                                    </td>
                                    <td class="column-job">
                                        <div class="im-job-name"><?php echo esc_html($app->job_title); ?></div>
                                        <div class="row-actions">
                                            <a href="<?php echo esc_url(get_permalink($app->job_id)); ?>" target="_blank"><?php esc_html_e('View Vacancy', 'indian-marketers-careers'); ?> &rarr;</a>
                                        </div>
                                    </td>
                                    <td class="column-status">
                                        <select class="im-status-select" data-id="<?php echo esc_attr($app->id); ?>">
                                            <option value="new" <?php selected($app->status, 'new'); ?>><?php esc_html_e('New', 'indian-marketers-careers'); ?></option>
                                            <option value="reviewed" <?php selected($app->status, 'reviewed'); ?>><?php esc_html_e('Reviewed', 'indian-marketers-careers'); ?></option>
                                            <option value="shortlisted" <?php selected($app->status, 'shortlisted'); ?>><?php esc_html_e('Shortlisted', 'indian-marketers-careers'); ?></option>
                                            <option value="rejected" <?php selected($app->status, 'rejected'); ?>><?php esc_html_e('Rejected', 'indian-marketers-careers'); ?></option>
                                        </select>
                                    </td>
                                    <td class="column-email">
                                        <?php if ($app->email_status === 'sent') : ?>
                                            <span class="im-tag im-tag-success"><?php esc_html_e('Sent', 'indian-marketers-careers'); ?></span>
                                        <?php else : ?>
                                            <span class="im-tag im-tag-danger"><?php esc_html_e('Failed', 'indian-marketers-careers'); ?></span>
                                            <a href="<?php echo esc_url($resend_url); ?>" class="im-resend-link" title="<?php echo esc_attr($app->email_error ?: 'Click to resend notification'); ?>">
                                                <?php esc_html_e('Retry', 'indian-marketers-careers'); ?>
                                            </a>
                                        <?php endif; ?>
                                    </td>
                                    <td class="column-resume">
                                        <a href="<?php echo esc_url($download_url); ?>" class="button button-small" title="<?php echo esc_attr($app->resume_original_name); ?>">
                                            <span class="dashicons dashicons-download" style="vertical-align: text-top; font-size: 16px;"></span>
                                            <?php esc_html_e('Download', 'indian-marketers-careers'); ?>
                                        </a>
                                        <div class="im-file-meta"><?php echo esc_html(size_format($app->resume_file_size, 1)); ?></div>
                                    </td>
                                    <td class="column-date">
                                        <?php echo esc_html(date('M j, Y', strtotime($app->created_at))); ?><br>
                                        <span class="im-time-meta"><?php echo esc_html(date('g:i A', strtotime($app->created_at))); ?></span>
                                    </td>
                                    <td class="column-actions">
                                        <a href="<?php echo esc_url($delete_url); ?>" class="im-delete-link" onclick="return confirm('<?php esc_attr_e('Are you sure you want to permanently delete this application and its resume?', 'indian-marketers-careers'); ?>');">
                                            <?php esc_html_e('Delete', 'indian-marketers-careers'); ?>
                                        </a>
                                    </td>
                                </tr>
                            <?php endforeach; ?>
                        <?php else : ?>
                            <tr>
                                <td colspan="9" style="text-align: center; padding: 24px;">
                                    <?php esc_html_e('No candidate applications found.', 'indian-marketers-careers'); ?>
                                </td>
                            </tr>
                        <?php endif; ?>
                    </tbody>
                </table>
            </form>
        </div>
        <?php
    }

    /**
     * Render admin action notice alerts
     */
    private static function render_admin_notices() {
        if (!isset($_GET['im_notice'])) {
            return;
        }

        $notice = sanitize_key($_GET['im_notice']);
        switch ($notice) {
            case 'deleted':
                echo '<div class="notice notice-success is-dismissible"><p>' . esc_html__('Application and associated resume were permanently deleted.', 'indian-marketers-careers') . '</p></div>';
                break;
            case 'bulk_deleted':
                echo '<div class="notice notice-success is-dismissible"><p>' . esc_html__('Selected applications have been deleted.', 'indian-marketers-careers') . '</p></div>';
                break;
            case 'status_updated':
                echo '<div class="notice notice-success is-dismissible"><p>' . esc_html__('Application status updated successfully.', 'indian-marketers-careers') . '</p></div>';
                break;
            case 'email_sent':
                echo '<div class="notice notice-success is-dismissible"><p>' . esc_html__('Notification email was dispatched successfully.', 'indian-marketers-careers') . '</p></div>';
                break;
            case 'email_failed':
                echo '<div class="notice notice-error is-dismissible"><p>' . esc_html__('Email delivery failed. Please verify your website SMTP mail settings.', 'indian-marketers-careers') . '</p></div>';
                break;
        }
    }
}
