<?php
/**
 * Template: Email Notification for Hiring Team
 *
 * @var object $application Application database record
 */

if (!defined('ABSPATH')) {
    exit;
}

$formatted_date = date('F j, Y \a\t g:i A', strtotime($application->created_at));
$ref_id = '#IMC-' . str_pad($application->id, 5, '0', STR_PAD_LEFT);
$file_size_formatted = size_format($application->resume_file_size, 2);
?>
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>New Job Application</title>
</head>
<body style="margin: 0; padding: 24px; background-color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1e293b; line-height: 1.6;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width: 620px; margin: 0 auto; background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; overflow: hidden; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
        <!-- Email Header -->
        <tr>
            <td style="padding: 32px; background-color: #0f172a; color: #ffffff;">
                <div style="color: #10b981; font-size: 12px; font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase; margin-bottom: 6px;">Indian Marketers Recruitment</div>
                <h1 style="margin: 0; font-size: 22px; font-weight: 700; color: #ffffff; line-height: 1.3;">New Candidate Application</h1>
            </td>
        </tr>

        <!-- Main Body -->
        <tr>
            <td style="padding: 32px;">
                <p style="margin-top: 0; font-size: 15px; color: #475569;">
                    A new candidate has submitted an application for the following vacancy:
                </p>

                <!-- Data Table -->
                <table width="100%" cellpadding="0" cellspacing="0" style="margin: 20px 0 28px 0; border-collapse: collapse; font-size: 14px;">
                    <tr>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #64748b; width: 140px; font-weight: 500;">Position Applied:</td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #0f172a; font-weight: 600; font-size: 15px;"><?php echo esc_html($application->job_title); ?></td>
                    </tr>
                    <tr>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #64748b; font-weight: 500;">Candidate Name:</td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #0f172a; font-weight: 600;"><?php echo esc_html($application->applicant_name); ?></td>
                    </tr>
                    <tr>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #64748b; font-weight: 500;">Mobile Number:</td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #00875a; font-weight: 600;">
                            <a href="tel:<?php echo esc_attr($application->mobile_number); ?>" style="color: #00875a; text-decoration: none;">
                                <?php echo esc_html($application->mobile_number); ?>
                            </a>
                        </td>
                    </tr>
                    <tr>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #64748b; font-weight: 500;">Application Ref:</td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #0f172a; font-family: monospace; font-size: 13px;"><?php echo esc_html($ref_id); ?></td>
                    </tr>
                    <tr>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #64748b; font-weight: 500;">Submission Date:</td>
                        <td style="padding: 12px 0; border-bottom: 1px solid #f1f5f9; color: #475569;"><?php echo esc_html($formatted_date); ?></td>
                    </tr>
                    <tr>
                        <td style="padding: 12px 0; color: #64748b; font-weight: 500;">Resume Attached:</td>
                        <td style="padding: 12px 0; color: #0f172a; font-weight: 500;">
                            <?php echo esc_html($application->resume_original_name); ?> (<?php echo esc_html($file_size_formatted); ?>) &mdash; <em>Attached</em>
                        </td>
                    </tr>
                </table>

                <!-- Security Box -->
                <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 18px; font-size: 13px; color: #64748b; line-height: 1.5;">
                    <strong style="color: #0f172a;">Privacy & Security Notice:</strong>
                    The applicant's resume is attached directly to this notification and is securely stored in Indian Marketers' protected, non-public directory. Resumes are protected against direct browser access and can only be downloaded by authorized recruitment administrators.
                </div>
            </td>
        </tr>

        <!-- Email Footer -->
        <tr>
            <td style="padding: 20px 32px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; text-align: center; font-size: 12px; color: #94a3b8;">
                &copy; <?php echo date('Y'); ?> Indian Marketers Careers System &bull; <a href="https://indianmarketers.in" style="color: #64748b; text-decoration: none;">indianmarketers.in</a>
            </td>
        </tr>
    </table>
</body>
</html>
