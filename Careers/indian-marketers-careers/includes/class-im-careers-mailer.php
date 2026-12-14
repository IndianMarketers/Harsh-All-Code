<?php
/**
 * Email Notification Service
 *
 * Dispatches styled notifications to marketing@indianmarketers.in with attached resumes,
 * tracks delivery status, and supports manual administrative retries.
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_Mailer {

    /**
     * Send new application notification email
     *
     * @param int|object $application Application ID or database record
     * @return array [ 'success' => bool, 'error' => string ]
     */
    public static function send_application_notification($application) {
        if (is_numeric($application)) {
            $application = IM_Careers_Database::get_application($application);
        }

        if (!$application) {
            return array(
                'success' => false,
                'error'   => 'Application record not found.',
            );
        }

        // Notification recipient
        $recipient = apply_filters('im_careers_notification_recipient', IM_CAREERS_NOTIFICATION_EMAIL, $application);

        // Subject: New Job Application | {Job Title} | {Applicant Name}
        $subject = sprintf(
            'New Job Application | %s | %s',
            $application->job_title,
            $application->applicant_name
        );

        // Render HTML email body
        $message = self::get_email_template($application);

        $headers = array(
            'Content-Type: text/html; charset=UTF-8',
            'From: Indian Marketers Careers <' . get_option('admin_email') . '>',
        );

        // Prepare resume attachment
        $attachments = array();
        if (!empty($application->resume_file_path) && file_exists($application->resume_file_path)) {
            // Attach if file size is within 5MB
            $size = filesize($application->resume_file_path);
            if ($size > 0 && $size <= IM_CAREERS_MAX_UPLOAD_SIZE) {
                $attachments[] = $application->resume_file_path;
            }
        }

        // Capture wp_mail errors if WP_Error is passed
        $mail_error = '';
        $error_catcher = function($wp_error) use (&$mail_error) {
            if (is_wp_error($wp_error)) {
                $mail_error = $wp_error->get_error_message();
            }
        };

        add_action('wp_mail_failed', $error_catcher);

        $sent = wp_mail($recipient, $subject, $message, $headers, $attachments);

        remove_action('wp_mail_failed', $error_catcher);

        if ($sent) {
            IM_Careers_Database::update_email_status($application->id, 'sent', null);
            return array(
                'success' => true,
                'error'   => '',
            );
        } else {
            $error_message = !empty($mail_error) ? $mail_error : 'wp_mail() returned false. Please verify your SMTP server configuration.';
            IM_Careers_Database::update_email_status($application->id, 'failed', $error_message);
            return array(
                'success' => false,
                'error'   => $error_message,
            );
        }
    }

    /**
     * Build HTML email body
     *
     * @param object $app
     * @return string
     */
    public static function get_email_template($app) {
        $template_file = IM_CAREERS_PLUGIN_DIR . 'templates/email-notification.php';

        if (file_exists($template_file)) {
            ob_start();
            $application = $app;
            include $template_file;
            return ob_get_clean();
        }

        // Fallback inline template
        return self::get_fallback_email_html($app);
    }

    /**
     * Fallback inline HTML template
     *
     * @param object $app
     * @return string
     */
    private static function get_fallback_email_html($app) {
        $formatted_date = date('F j, Y \a\t g:i A', strtotime($app->created_at));
        $ref_id = '#IMC-' . str_pad($app->id, 5, '0', STR_PAD_LEFT);
        $file_size_formatted = size_format($app->resume_file_size, 2);

        $html = '<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>New Job Application</title>
</head>
<body style="margin:0;padding:24px;background-color:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,Helvetica,Arial,sans-serif;color:#1e293b;line-height:1.6;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;margin:0 auto;background-color:#ffffff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;box-shadow:0 4px 6px -1px rgba(0,0,0,0.05);">
        <tr>
            <td style="padding:28px 32px;background-color:#0f172a;color:#ffffff;">
                <div style="color:#10b981;font-size:12px;font-weight:700;letter-spacing:1px;text-transform:uppercase;margin-bottom:6px;">Indian Marketers Recruitment</div>
                <h1 style="margin:0;font-size:22px;font-weight:700;color:#ffffff;line-height:1.3;">New Candidate Application</h1>
            </td>
        </tr>
        <tr>
            <td style="padding:32px;">
                <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:24px;border-collapse:collapse;">
                    <tr>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;width:140px;">Position:</td>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#0f172a;font-weight:600;font-size:15px;">' . esc_html($app->job_title) . '</td>
                    </tr>
                    <tr>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;">Applicant Name:</td>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#0f172a;font-weight:600;font-size:15px;">' . esc_html($app->applicant_name) . '</td>
                    </tr>
                    <tr>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;">Mobile Number:</td>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#00875a;font-weight:600;font-size:15px;"><a href="tel:' . esc_attr($app->mobile_number) . '" style="color:#00875a;text-decoration:none;">' . esc_html($app->mobile_number) . '</a></td>
                    </tr>
                    <tr>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;">Application Ref:</td>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;">' . esc_html($ref_id) . '</td>
                    </tr>
                    <tr>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;">Submission Date:</td>
                        <td style="padding:10px 0;border-bottom:1px solid #f1f5f9;color:#64748b;font-size:14px;">' . esc_html($formatted_date) . '</td>
                    </tr>
                    <tr>
                        <td style="padding:10px 0;color:#64748b;font-size:14px;">Resume File:</td>
                        <td style="padding:10px 0;color:#0f172a;font-size:14px;font-weight:500;">' . esc_html($app->resume_original_name) . ' (' . esc_html($file_size_formatted) . ') &mdash; <em>Attached</em></td>
                    </tr>
                </table>
                <div style="background-color:#f8fafc;padding:16px 20px;border-radius:8px;border:1px solid #e2e8f0;font-size:13px;color:#64748b;">
                    <strong>Security Notice:</strong> The applicant\'s resume is attached to this notification and stored in Indian Marketers\' secure, access-controlled directory. You may also review or manage this application in your WordPress dashboard under <em>Careers Applications</em>.
                </div>
            </td>
        </tr>
        <tr>
            <td style="padding:20px 32px;background-color:#f8fafc;border-top:1px solid #e2e8f0;text-align:center;font-size:12px;color:#94a3b8;">
                &copy; ' . date('Y') . ' Indian Marketers Careers System &bull; <a href="https://indianmarketers.in" style="color:#64748b;text-decoration:none;">indianmarketers.in</a>
            </td>
        </tr>
    </table>
</body>
</html>';

        return $html;
    }
}
