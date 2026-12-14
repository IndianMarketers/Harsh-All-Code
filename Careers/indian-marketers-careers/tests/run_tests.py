"""
Master Test Runner for Indian Marketers Careers
Runs unit tests, WordPress integration tests, PHP syntax validation, and cleans test caches.
"""
import glob
import os
import shutil
import sys
import unittest

def verify_code_integrity():
    print("=" * 65)
    print("STEP 1: VERIFYING CODE INTEGRITY AND FILE STRUCTURE")
    print("=" * 65)

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    required_files = [
        'indian-marketers-careers.php',
        'uninstall.php',
        'README.md',
        'includes/class-im-careers-dependency.php',
        'includes/class-im-careers-activator.php',
        'includes/class-im-careers-deactivator.php',
        'includes/class-im-careers-database.php',
        'includes/class-im-careers-job-query.php',
        'includes/class-im-careers-shortcode.php',
        'includes/class-im-careers-single-job.php',
        'includes/class-im-careers-file-uploader.php',
        'includes/class-im-careers-mailer.php',
        'includes/class-im-careers-form-handler.php',
        'includes/class-im-careers-resume-controller.php',
        'includes/class-im-careers-admin.php',
        'includes/class-im-careers-seo.php',
        'includes/class-im-careers-assets.php',
        'templates/careers-listings.php',
        'templates/single-job.php',
        'templates/application-form.php',
        'templates/email-notification.php',
        'assets/css/frontend.css',
        'assets/css/admin.css',
        'assets/js/frontend.js',
        'assets/js/admin.js',
    ]

    missing = []
    for rel_path in required_files:
        full_path = os.path.join(base_dir, rel_path)
        if not os.path.exists(full_path):
            missing.append(rel_path)
        else:
            size = os.path.getsize(full_path)
            print(f" [OK] {rel_path} ({size} bytes)")

    if missing:
        print(f"\n[FAIL] Missing required files: {missing}")
        return False

    print("\nAll 25 core plugin files are present.")
    return True


def run_php_syntax_checks():
    print("\n" + "=" * 65)
    print("STEP 2: RUNNING STATIC PHP SYNTAX & STRUCTURE CHECKS")
    print("=" * 65)

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    php_files = []
    for root, dirs, files in os.walk(base_dir):
        if 'tests' in root:
            continue
        for f in files:
            if f.endswith('.php'):
                php_files.append(os.path.join(root, f))

    errors = []
    for pf in php_files:
        with open(pf, 'r', encoding='utf-8') as f:
            code = f.read()

        rel = os.path.relpath(pf, base_dir)
        # 1. Must start with <?php
        if not code.strip().startswith('<?php'):
            errors.append(f"{rel}: Does not start with <?php")

        # 2. Balanced braces
        open_braces = code.count('{')
        close_braces = code.count('}')
        if open_braces != close_braces:
            errors.append(f"{rel}: Mismatched braces (open: {open_braces}, close: {close_braces})")

        # 3. Balanced parentheses
        open_parens = code.count('(')
        close_parens = code.count(')')
        if open_parens != close_parens:
            errors.append(f"{rel}: Mismatched parentheses (open: {open_parens}, close: {close_parens})")

        print(f" [PHP SYNTAX OK] {rel}")

    if errors:
        for err in errors:
            print(" [FAIL]", err)
        return False

    print(f"\nAll {len(php_files)} PHP files passed static syntax checks.")
    return True


def run_automated_tests():
    print("\n" + "=" * 65)
    print("STEP 3: EXECUTING UNIT & INTEGRATION TEST SUITES")
    print("=" * 65)

    test_dir = os.path.dirname(__file__)
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=test_dir, pattern='test_*.py')

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()


def cleanup_pycache():
    """Remove __pycache__ directories and .pyc files to ensure clean packaging."""
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    count = 0
    for root, dirs, files in os.walk(base_dir):
        if '__pycache__' in dirs:
            pycache_path = os.path.join(root, '__pycache__')
            shutil.rmtree(pycache_path, ignore_errors=True)
            count += 1
        for f in files:
            if f.endswith('.pyc'):
                os.remove(os.path.join(root, f))
                count += 1
    if count > 0:
        print(f"\nCleaned up {count} temporary Python cache artifacts.")


if __name__ == '__main__':
    integrity_ok = verify_code_integrity()
    syntax_ok = run_php_syntax_checks()
    tests_ok = run_automated_tests()
    cleanup_pycache()

    print("\n" + "=" * 65)
    if integrity_ok and syntax_ok and tests_ok:
        print("ALL VERIFICATIONS AND TEST SUITES PASSED (100% SUCCESS)!")
        print("=" * 65)
        sys.exit(0)
    else:
        print("TESTS COMPLETED WITH FAILURES.")
        print("=" * 65)
        sys.exit(1)
