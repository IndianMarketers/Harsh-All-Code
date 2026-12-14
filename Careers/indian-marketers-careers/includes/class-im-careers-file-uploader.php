<?php
/**
 * Secure File Uploader and Storage Controller
 *
 * Implements strict private storage security:
 * - Enforces resume storage in a verified private directory strictly outside the public web root
 * - Rejects any storage directory located within DOCUMENT_ROOT, ABSPATH, or WP_CONTENT_DIR
 * - Does NOT fall back to publicly accessible WordPress uploads
 * - Fails securely and disables submissions if private storage cannot be established
 * - Binary magic byte / signature verification for PDF and DOCX
 * - Strict extension, MIME type, and double-extension blocking
 * - Cryptographically randomized 128-bit hex filenames
 * - Path traversal defense and secure deletion
 */

if (!defined('ABSPATH')) {
    exit;
}

class IM_Careers_File_Uploader {

    /**
     * Maximum allowed file size in bytes (5 MB)
     */
    const MAX_FILE_SIZE = 5242880;

    /**
     * Allowed file extensions
     */
    const ALLOWED_EXTENSIONS = array('pdf', 'docx');

    /**
     * Allowed MIME types
     */
    const ALLOWED_MIME_TYPES = array(
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/msword',
        'application/zip',
        'application/x-zip-compressed',
    );

    /**
     * Resolve and return the absolute path to the verified private storage directory.
     * Returns false if safe private storage outside the public web root cannot be established.
     *
     * Hierarchy:
     * 1. Constant IM_CAREERS_RESUMES_DIR (if defined in wp-config.php)
     * 2. Filter 'im_careers_storage_dir'
     * 3. Automatic detection: directory outside DOCUMENT_ROOT and ABSPATH
     *
     * @return string|false Absolute directory path or false if unestablished
     */
    public static function get_upload_dir_path() {
        // 1. Explicit constant defined by administrator in wp-config.php
        if (defined('IM_CAREERS_RESUMES_DIR') && !empty(IM_CAREERS_RESUMES_DIR)) {
            $configured = untrailingslashit(IM_CAREERS_RESUMES_DIR);
            if (self::is_strictly_outside_webroot($configured)) {
                self::ensure_directory_exists($configured);
                if (is_dir($configured) && is_writable($configured)) {
                    return $configured;
                }
            }
            return false; // Configured directory failed outside-webroot or writability check
        }

        // 2. Filterable storage directory
        $filtered = apply_filters('im_careers_storage_dir', null);
        if (!empty($filtered)) {
            $filtered_dir = untrailingslashit($filtered);
            if (self::is_strictly_outside_webroot($filtered_dir)) {
                self::ensure_directory_exists($filtered_dir);
                if (is_dir($filtered_dir) && is_writable($filtered_dir)) {
                    return $filtered_dir;
                }
            }
            return false;
        }

        // 3. Automatic detection outside document root
        $candidate_dirs = self::get_candidate_private_dirs();
        foreach ($candidate_dirs as $candidate) {
            if (self::is_strictly_outside_webroot($candidate)) {
                self::ensure_directory_exists($candidate);
                if (is_dir($candidate) && is_writable($candidate)) {
                    return $candidate;
                }
            }
        }

        // Do NOT fall back to public uploads. Return false to fail securely.
        return false;
    }

    /**
     * Generate potential candidate private paths outside the web root
     *
     * @return array
     */
    private static function get_candidate_private_dirs() {
        $candidates = array();

        // Candidate 1: Parent of DOCUMENT_ROOT
        if (!empty($_SERVER['DOCUMENT_ROOT'])) {
            $doc_root = realpath($_SERVER['DOCUMENT_ROOT']);
            if ($doc_root && dirname($doc_root)) {
                $candidates[] = dirname($doc_root) . DIRECTORY_SEPARATOR . 'im-careers-resumes';
            }
        }

        // Candidate 2: Parent of ABSPATH
        $webroot = realpath(untrailingslashit(ABSPATH));
        if ($webroot && dirname($webroot)) {
            $candidates[] = dirname($webroot) . DIRECTORY_SEPARATOR . 'im-careers-private-resumes';
        }

        return array_unique($candidates);
    }

    /**
     * Get all known public web roots that files must NOT reside within
     *
     * @return array List of normalized realpath web roots
     */
    public static function get_known_web_roots() {
        $roots = array();

        if (!empty($_SERVER['DOCUMENT_ROOT'])) {
            $doc_root = realpath($_SERVER['DOCUMENT_ROOT']);
            if ($doc_root) {
                $roots[] = untrailingslashit($doc_root);
            }
        }

        if (defined('ABSPATH')) {
            $abspath = realpath(ABSPATH);
            if ($abspath) {
                $roots[] = untrailingslashit($abspath);
            }
        }

        if (defined('WP_CONTENT_DIR')) {
            $content_dir = realpath(WP_CONTENT_DIR);
            if ($content_dir) {
                $roots[] = untrailingslashit($content_dir);
            }
        }

        return array_unique(array_filter($roots));
    }

    /**
     * Strictly verify whether a target directory is outside ALL known public web roots.
     * Does NOT assume dirname(ABSPATH) is safe without testing against DOCUMENT_ROOT.
     *
     * @param string $path
     * @return bool
     */
    public static function is_strictly_outside_webroot($path) {
        if (empty($path)) {
            return false;
        }

        // Determine existing path or existing ancestor to resolve realpath
        $check_path = $path;
        while (!file_exists($check_path) && dirname($check_path) !== $check_path) {
            $check_path = dirname($check_path);
        }

        $real_target = realpath($check_path);
        if (!$real_target) {
            return false;
        }

        $web_roots = self::get_known_web_roots();
        if (empty($web_roots)) {
            // Cannot establish web roots -> fail securely
            return false;
        }

        foreach ($web_roots as $root) {
            $root_with_sep = untrailingslashit($root) . DIRECTORY_SEPARATOR;
            $target_with_sep = untrailingslashit($real_target) . DIRECTORY_SEPARATOR;

            // Target is inside web root or is the web root itself
            if (strpos($target_with_sep, $root_with_sep) === 0 || $real_target === $root) {
                return false;
            }

            // Also check case-insensitive match for Windows platforms
            if (stripos($target_with_sep, $root_with_sep) === 0 || strcasecmp($real_target, $root) === 0) {
                return false;
            }
        }

        return true;
    }

    /**
     * Ensure a private directory exists with defensive protections
     *
     * @param string $dir
     */
    public static function ensure_directory_exists($dir) {
        if (!file_exists($dir)) {
            @wp_mkdir_p($dir);
        }

        if (is_dir($dir)) {
            @chmod($dir, 0750);

            // Add index.php and htaccess as defense-in-depth in case of misconfiguration
            $index_php = trailingslashit($dir) . 'index.php';
            if (!file_exists($index_php)) {
                @file_put_contents($index_php, "<?php\nhttp_response_code(403);\nexit('Direct access forbidden.');\n");
            }

            $htaccess = trailingslashit($dir) . '.htaccess';
            if (!file_exists($htaccess)) {
                $content = "# Deny all direct web access\n" .
                           "<IfModule mod_authz_core.c>\n" .
                           "    Require all denied\n" .
                           "</IfModule>\n" .
                           "<IfModule !mod_authz_core.c>\n" .
                           "    Order deny,allow\n" .
                           "    Deny from all\n" .
                           "</IfModule>\n";
                @file_put_contents($htaccess, $content);
            }
        }
    }

    /**
     * Verify storage security before processing uploads.
     * Never claims storage is secure simply because .htaccess or index.php exist.
     * Requires verified private storage strictly outside the public web root.
     *
     * @return array [ 'secure' => bool, 'is_outside' => bool, 'reason' => string, 'path' => string ]
     */
    public static function verify_storage_security() {
        $storage_dir = self::get_upload_dir_path();

        if ($storage_dir === false || empty($storage_dir)) {
            return array(
                'secure'     => false,
                'is_outside' => false,
                'reason'     => __('Private resume storage outside the public web root has not been established. To enable submissions, define IM_CAREERS_RESUMES_DIR in wp-config.php pointing to a writable directory outside the public web root.', 'indian-marketers-careers'),
                'path'       => '',
            );
        }

        if (!is_dir($storage_dir) || !is_writable($storage_dir)) {
            return array(
                'secure'     => false,
                'is_outside' => false,
                'reason'     => sprintf(
                    /* translators: %s: Directory path */
                    __('Private resume directory (%s) exists but is not writable by the web server process.', 'indian-marketers-careers'),
                    esc_html($storage_dir)
                ),
                'path'       => $storage_dir,
            );
        }

        if (!self::is_strictly_outside_webroot($storage_dir)) {
            return array(
                'secure'     => false,
                'is_outside' => false,
                'reason'     => __('Configured resume directory is inside the publicly accessible document root. Storage must reside outside the web root.', 'indian-marketers-careers'),
                'path'       => $storage_dir,
            );
        }

        return array(
            'secure'     => true,
            'is_outside' => true,
            'reason'     => '',
            'path'       => realpath($storage_dir),
        );
    }

    /**
     * Process and validate uploaded resume file
     *
     * @param array $file_array $_FILES['resume']
     * @return array [ 'success' => bool, 'error' => string, 'data' => array|null ]
     */
    public static function process_upload($file_array) {
        // Enforce storage security gate
        $security_check = self::verify_storage_security();
        if (!$security_check['secure']) {
            return array(
                'success' => false,
                'error'   => __('Candidate submissions are temporarily unavailable because private resume storage has not been established. Please contact recruitment at marketing@indianmarketers.in.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        $target_dir = $security_check['path'];

        if (!isset($file_array['error']) || is_array($file_array['error'])) {
            return array(
                'success' => false,
                'error'   => __('Invalid file upload payload.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        // Check standard PHP upload errors
        switch ($file_array['error']) {
            case UPLOAD_ERR_OK:
                break;
            case UPLOAD_ERR_INI_SIZE:
            case UPLOAD_ERR_FORM_SIZE:
                return array(
                    'success' => false,
                    'error'   => __('File size exceeds the 5 MB limit.', 'indian-marketers-careers'),
                    'data'    => null,
                );
            case UPLOAD_ERR_NO_FILE:
                return array(
                    'success' => false,
                    'error'   => __('Please upload your resume.', 'indian-marketers-careers'),
                    'data'    => null,
                );
            default:
                return array(
                    'success' => false,
                    'error'   => __('File upload failed due to a server error. Please try again.', 'indian-marketers-careers'),
                    'data'    => null,
                );
        }

        // Validate file size
        $file_size = (int) $file_array['size'];
        if ($file_size <= 0 || $file_size > self::MAX_FILE_SIZE) {
            return array(
                'success' => false,
                'error'   => __('Resume must be smaller than 5 MB.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        $tmp_path = $file_array['tmp_name'];
        if (!is_uploaded_file($tmp_path)) {
            return array(
                'success' => false,
                'error'   => __('Security violation: upload source validation failed.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        $original_filename = sanitize_file_name($file_array['name']);

        // Check for null bytes
        if (strpos($original_filename, "\0") !== false) {
            return array(
                'success' => false,
                'error'   => __('Invalid characters in filename.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        // Validate extension
        $file_ext = strtolower(pathinfo($original_filename, PATHINFO_EXTENSION));
        if (!in_array($file_ext, self::ALLOWED_EXTENSIONS, true)) {
            return array(
                'success' => false,
                'error'   => __('Only PDF and DOCX files are accepted.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        // Block double extensions (e.g. resume.php.pdf)
        $filename_parts = explode('.', $original_filename);
        if (count($filename_parts) > 2) {
            $dangerous_exts = array('php', 'phtml', 'phar', 'exe', 'sh', 'js', 'py', 'pl', 'cgi', 'asp', 'aspx', 'jsp', 'htm', 'html');
            foreach ($filename_parts as $part) {
                if (in_array(strtolower($part), $dangerous_exts, true)) {
                    return array(
                        'success' => false,
                        'error'   => __('Suspicious file structure detected.', 'indian-marketers-careers'),
                        'data'    => null,
                    );
                }
            }
        }

        // Verify MIME type
        $detected_mime = self::detect_mime_type($tmp_path);
        if (!in_array($detected_mime, self::ALLOWED_MIME_TYPES, true)) {
            return array(
                'success' => false,
                'error'   => __('File type validation failed. Please upload a standard PDF or DOCX document.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        // Verify binary magic bytes
        if (!self::verify_magic_bytes($tmp_path, $file_ext)) {
            return array(
                'success' => false,
                'error'   => __('File content does not match the expected PDF or DOCX format.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        // Generate unguessable randomized filename
        $random_token = bin2hex(random_bytes(16));
        $stored_filename = 'resume_' . $random_token . '.' . $file_ext;
        $target_path = trailingslashit($target_dir) . $stored_filename;

        if (!move_uploaded_file($tmp_path, $target_path)) {
            return array(
                'success' => false,
                'error'   => __('Failed to safely store the resume in private storage. Please check directory permissions.', 'indian-marketers-careers'),
                'data'    => null,
            );
        }

        // Restrict file permissions (owner read/write only)
        @chmod($target_path, 0600);

        return array(
            'success' => true,
            'error'   => '',
            'data'    => array(
                'original_name'   => $original_filename,
                'stored_filename' => $stored_filename,
                'file_path'       => $target_path,
                'mime_type'       => $detected_mime,
                'file_size'       => $file_size,
            ),
        );
    }

    /**
     * Detect file MIME type securely
     *
     * @param string $path
     * @return string
     */
    private static function detect_mime_type($path) {
        if (function_exists('finfo_open')) {
            $finfo = finfo_open(FILEINFO_MIME_TYPE);
            $mime = finfo_file($finfo, $path);
            finfo_close($finfo);
            if (!empty($mime)) {
                return $mime;
            }
        }

        if (function_exists('mime_content_type')) {
            $mime = mime_content_type($path);
            if (!empty($mime)) {
                return $mime;
            }
        }

        return '';
    }

    /**
     * Inspect file magic bytes for PDF and DOCX
     *
     * @param string $path
     * @param string $ext
     * @return bool
     */
    public static function verify_magic_bytes($path, $ext) {
        $handle = @fopen($path, 'rb');
        if (!$handle) {
            return false;
        }

        $header = fread($handle, 8);
        fclose($handle);

        if ($ext === 'pdf') {
            // PDF must start with %PDF- (0x25 0x50 0x44 0x46 0x2D)
            return strpos($header, '%PDF-') === 0;
        }

        if ($ext === 'docx') {
            // DOCX is a PKZIP container starting with PK\x03\x04
            $is_pk = (substr($header, 0, 4) === "PK\x03\x04");
            if (!$is_pk) {
                return false;
            }

            // Inspect internal Word OpenXML structure if ZipArchive is available
            if (class_exists('ZipArchive')) {
                $zip = new ZipArchive();
                if ($zip->open($path) === true) {
                    $has_content_types = ($zip->locateName('[Content_Types].xml') !== false);
                    $has_word_dir = ($zip->locateName('word/document.xml') !== false || $zip->locateName('word/') !== false);
                    $zip->close();
                    return $has_content_types || $has_word_dir;
                }
            }

            return true;
        }

        return false;
    }

    /**
     * Safely delete a file from the verified private storage directory
     *
     * @param string $file_path
     * @return bool
     */
    public static function delete_file($file_path) {
        $storage_dir = self::get_upload_dir_path();
        if (!$storage_dir) {
            return false;
        }

        $target_dir = realpath($storage_dir);
        $real_path = realpath($file_path);

        // Security check: ensure path is strictly within the private storage directory
        if ($real_path && $target_dir && strpos($real_path, $target_dir . DIRECTORY_SEPARATOR) === 0 && is_file($real_path)) {
            return @unlink($real_path);
        }

        return false;
    }
}
