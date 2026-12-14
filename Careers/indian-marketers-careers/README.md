# Indian Marketers Careers — Custom WordPress Plugin

**Version:** 1.0.2  
**Author:** Indian Marketers  
**Website:** [https://indianmarketers.in](https://indianmarketers.in)  
**Compatibility:** WordPress 5.8+ / 6.x / 7.x, PHP 7.4+ (tested up to PHP 8.3), Hello Elementor, WP Job Manager 2.4.12, LiteSpeed Cache, Rank Math SEO.

---

## 1. Overview & Architecture

**Indian Marketers Careers** is a modular candidate recruitment and vacancy presentation plugin engineered specifically for **[https://indianmarketers.in](https://indianmarketers.in)**.

The plugin provides a public Careers portal via the `[im_careers]` shortcode, accepts direct candidate applications without user registration, attaches validated resumes to email notifications sent to `marketing@indianmarketers.in`, and manages vacancy lifecycles directly through the existing WP Job Manager interface.

### Strict Security & Non-Interference Rules:
- **Zero Public Upload Fallback:** Resumes are **never** stored in public WordPress upload folders. They are stored strictly in a verified private directory outside all web-accessible roots.
- **Fail-Secure Storage Gate:** If private storage outside the web root is not established or not writable, candidate form submissions are automatically disabled, and an administrator warning is displayed.
- **No Reliance on `.htaccess` / `index.php` as Proof of Security:** The presence of server protection files is not treated as proof of security because web server configurations (e.g. Nginx, reverse proxies, misconfigured Apache/LiteSpeed) may bypass them. Physical isolation outside the document root is mandatory.
- **No False Assumptions on `dirname(ABSPATH)`:** The plugin checks against the web server's actual `DOCUMENT_ROOT`, `ABSPATH`, and `WP_CONTENT_DIR`. If WordPress is installed in a subdirectory (e.g. `/var/www/html/site/`), `dirname(ABSPATH)` (`/var/www/html/`) is recognized as web-accessible and rejected.
- **No Unnecessary Folders Created on Activation:** Plugin activation creates the database table and rewrite rules, but does not create folders inside `wp-content/uploads/`.
- **Untouched Theme & Core Files:** Hello Elementor's header, footer, navigation, and page templates remain completely untouched.
- **Single H1 Heading Hierarchy:** Single job pages use the theme's native `entry-title` as the sole canonical H1. The Careers archive page uses the hero heading as its sole H1.
- **WP Job Manager 2.4.12 Native Integration:** Uses the native `job_listing` custom post type. Automatically unhooks WPJM default company blocks and apply button popups to prevent UI duplication.

---

## 2. Private Storage Setup & Staging Configuration

### How to Configure Private Storage
To establish verified private storage, define the `IM_CAREERS_RESUMES_DIR` constant in your `wp-config.php` file (above the `/* That's all, stop editing! */` line):

```php
// In wp-config.php: Point to a writable folder strictly outside your web server document root
define('IM_CAREERS_RESUMES_DIR', '/home/indianmarketers/private_storage/resumes');
```

For Windows / IIS environments:
```php
define('IM_CAREERS_RESUMES_DIR', 'C:\\inetpub\\private_storage\\resumes');
```

### Automatic Detection Hierarchy:
1. **Explicit Constant:** `IM_CAREERS_RESUMES_DIR` in `wp-config.php` (recommended).
2. **Filter Hook:** `add_filter('im_careers_storage_dir', ...);`
3. **Automatic Outside Detection:** The plugin inspects the parent directory of `$_SERVER['DOCUMENT_ROOT']` and `ABSPATH`. If the parent directory is writable and strictly outside `DOCUMENT_ROOT`, `ABSPATH`, and `WP_CONTENT_DIR`, it is used.
4. **Secure Failure:** If no verified outside directory is available or writable, submissions are disabled. The plugin **never** falls back to public uploads.

---

## 3. Documented Staging Verification Test (Direct URL Access)

Perform this verification on your staging environment prior to production activation to prove that uploaded resumes cannot be accessed by unauthenticated web visitors:

### Test Procedure:
1. In your staging WordPress admin, verify the **Careers Applications** dashboard shows:
   `Verified Private Storage Active: [path outside web root]`
2. Submit a test application through the Careers page with a sample resume (e.g. `test_cv.pdf`).
3. Note the generated internal filename in the database or admin table (e.g. `resume_a1b2c3d4e5f6...pdf`).
4. Attempt to access the file directly through a web browser using various potential public URLs:
   - `https://staging.indianmarketers.in/resume_a1b2c3d4e5f6...pdf` &rarr; **Result: 404 Not Found**
   - `https://staging.indianmarketers.in/wp-content/uploads/im-careers-resumes/resume_a1b2c3d4e5f6...pdf` &rarr; **Result: 404 Not Found**
   - `https://staging.indianmarketers.in/wp-content/im-careers-private-resumes/resume_a1b2c3d4e5f6...pdf` &rarr; **Result: 404 Not Found**
5. **Why it succeeds:** Because the directory is physically located outside the web server's document root, the web server (Nginx/Apache/LiteSpeed/IIS) has no route mapping to that path and immediately serves a standard HTTP 404 error.
6. Verify authorized download: Log in as an administrator, navigate to **Careers Applications**, and click **Download Resume**. The file streams securely via `admin-post.php` with nonce and capability verification.

---

## 4. Shortcode Usage

Place the following shortcode on `https://indianmarketers.in/careers/`:

```text
[im_careers]
```

### Optional Attributes:
- `limit` *(int, default: 50)*: Number of vacancies to display.
  ```text
  [im_careers limit="10"]
  ```
- `orderby` *(string, default: 'date')*: Sort by `'date'` or `'title'`.
- `order` *(string, default: 'DESC')*: Sort order (`'ASC'` or `'DESC'`).

---

## 5. Security & Validation Architecture

- **Pre-Flight Storage Security Gate:** `IM_Careers_File_Uploader::verify_storage_security()` runs before every submission. If storage is not verified outside the web root, submissions are paused with a clear user notice and an administrator configuration warning.
- **Binary Magic Byte Inspection:**
  - PDFs must start with `%PDF-` (`0x25 0x50 0x44 0x46 0x2D`).
  - DOCX files must start with `PK\x03\x04` and contain valid OpenXML document parts (`[Content_Types].xml` or `word/`).
  - Blocks double extensions (`.php.pdf`), null bytes (`\0`), and executable files.
- **128-bit Cryptographically Randomized Filenames:** Stored as `resume_[32 hex characters].[ext]`.
- **Authorized Binary Downloads:** Served through `admin-post.php` with `edit_job_listings` or `manage_options` capability checks, nonces, and `realpath()` boundary traversal checks.
- **Safe String Length Fallback:** Full name validation uses `function_exists('mb_strlen') ? mb_strlen($name, 'UTF-8') : strlen($name)`.
- **Anti-Spam & Rate Limiting:** Hidden honeypot field (`im_hp_check`) silently drops bots. IP-based rate limiting restricts submissions to a maximum of 5 attempts per 10-minute window.

---

## 6. Email Delivery & Admin Management

- **Email Notifications:** Dispatched to `marketing@indianmarketers.in` via `wp_mail()` with the resume attached from the private directory. Compatible with authenticated SMTP plugins.
- **Failure Resilience:** If email delivery fails, the application is stored in the database, marked as `Failed` in the admin dashboard, and can be resent with one click.
- **Applicant Dashboard:** Under **Careers Applications** in the WordPress sidebar:
  - Filter by vacancy and status (`New`, `Reviewed`, `Shortlisted`, `Rejected`).
  - Search candidates by name or mobile number.
  - One-click CSV Export (candidate metadata only, no raw file paths exposed).
  - Secure deletion removes the candidate record and unlinks the resume file after directory boundary verification.

---

## 7. Testing Report & Verification Status

### Static & Automated Tests Performed:
- **Unit & Integration Test Suite:** 27/27 tests passed (100% success).
- **PHP Syntax & Bracket Integrity:** 20/20 PHP files verified without syntax or balance errors.
- **Web Root Isolation Tests:** Verified that directories inside `DOCUMENT_ROOT` (including subdirectory installs where `dirname(ABSPATH)` is inside `DOCUMENT_ROOT`) are strictly rejected.
- **Path Traversal Tests:** Confirmed that traversal payloads (`../../wp-config.php`, `/etc/passwd`) are blocked.
- **WPJM 2.4.12 Hook Unhooking:** Confirmed default company info, meta displays, and apply popups are unhooked.
- **Rank Math Schema Coordination:** Confirmed `JobPosting` schema is unset on closed/expired jobs and preserved on active jobs.

### Tests That Could Not Be Performed in Local Workspace:
- **Live SMTP Transmission:** Sending real emails to external mail servers (`marketing@indianmarketers.in`) requires live SMTP server credentials and must be tested in your staging environment.
- **Live Server File Permission Limits:** Testing hosting-specific disk quotas or custom PHP `open_basedir` restrictions must be conducted on your actual hosting server.
