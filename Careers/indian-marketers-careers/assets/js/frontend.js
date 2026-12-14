/**
 * Indian Marketers Careers - Frontend Interactive Controller
 *
 * Vanilla JavaScript application handler: client-side validation, drag-and-drop
 * file selection, AJAX submission, accessible alerts, and state management.
 */

(function () {
    'use strict';

    function initCareersApp() {
        var forms = document.querySelectorAll('.im-application-form');
        if (!forms.length) {
            return;
        }

        forms.forEach(function (form) {
            setupForm(form);
        });
    }

    function setupForm(form) {
        var fileInput = form.querySelector('.im-form-file');
        var uploadWrapper = form.querySelector('.im-file-upload-wrapper');
        var selectedFileLabel = form.querySelector('.im-selected-filename');
        var submitBtn = form.querySelector('.im-btn-submit');
        var btnText = form.querySelector('.im-btn-text');
        var btnSpinner = form.querySelector('.im-btn-spinner');
        var alertBox = form.querySelector('.im-form-alert');

        // File Selection & Drag-and-Drop
        if (fileInput && uploadWrapper) {
            ['dragenter', 'dragover'].forEach(function (eventName) {
                uploadWrapper.addEventListener(eventName, function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    uploadWrapper.classList.add('is-dragover');
                }, false);
            });

            ['dragleave', 'drop'].forEach(function (eventName) {
                uploadWrapper.addEventListener(eventName, function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    uploadWrapper.classList.remove('is-dragover');
                }, false);
            });

            uploadWrapper.addEventListener('drop', function (e) {
                var dt = e.dataTransfer;
                if (dt && dt.files && dt.files.length) {
                    fileInput.files = dt.files;
                    updateFileLabel(dt.files[0]);
                }
            });

            fileInput.addEventListener('change', function () {
                if (fileInput.files && fileInput.files.length) {
                    updateFileLabel(fileInput.files[0]);
                } else if (selectedFileLabel) {
                    selectedFileLabel.style.display = 'none';
                    selectedFileLabel.textContent = '';
                }
            });
        }

        function updateFileLabel(file) {
            if (!file || !selectedFileLabel) return;

            var fileName = file.name;
            var fileSizeMB = (file.size / (1024 * 1024)).toFixed(2);
            selectedFileLabel.textContent = fileName + ' (' + fileSizeMB + ' MB)';
            selectedFileLabel.style.display = 'inline-block';
        }

        // Form Submit Handler
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            clearAlert();

            var strings = (window.imCareersData && window.imCareersData.strings) || {};
            var maxBytes = (window.imCareersData && window.imCareersData.maxFileSize) || 5242880;

            var nameInput = form.querySelector('input[name="applicant_name"]');
            var phoneInput = form.querySelector('input[name="mobile_number"]');
            var privacyInput = form.querySelector('input[name="privacy_acknowledged"]');

            // 1. Validate Full Name
            var nameVal = nameInput ? nameInput.value.trim() : '';
            if (!nameVal || nameVal.length < 2) {
                showAlert(strings.requiredFields || 'Please enter your full name.', 'error');
                if (nameInput) nameInput.focus();
                return;
            }

            // 2. Validate Mobile
            var phoneVal = phoneInput ? phoneInput.value.trim() : '';
            var digitsOnly = phoneVal.replace(/[^0-9]/g, '');
            if (digitsOnly.length < 10 || digitsOnly.length > 15) {
                showAlert(strings.invalidPhone || 'Please enter a valid mobile number (10 to 15 digits).', 'error');
                if (phoneInput) phoneInput.focus();
                return;
            }

            // 3. Validate Resume File
            if (!fileInput || !fileInput.files || !fileInput.files.length) {
                showAlert(strings.requiredFields || 'Please select your resume file.', 'error');
                return;
            }

            var file = fileInput.files[0];
            if (file.size > maxBytes) {
                showAlert(strings.fileTooLarge || 'Resume must be smaller than 5 MB.', 'error');
                return;
            }

            var ext = file.name.split('.').pop().toLowerCase();
            if (ext !== 'pdf' && ext !== 'docx') {
                showAlert(strings.invalidFileType || 'Only PDF and DOCX files are accepted.', 'error');
                return;
            }

            // 4. Validate Privacy Checkbox
            if (privacyInput && !privacyInput.checked) {
                showAlert(strings.requiredFields || 'Please acknowledge the recruitment privacy policy.', 'error');
                privacyInput.focus();
                return;
            }

            // Prepare Payload
            var formData = new FormData(form);

            // Set loading state
            setLoading(true);

            var ajaxUrl = (window.imCareersData && window.imCareersData.ajaxUrl) || '/wp-admin/admin-ajax.php';

            fetch(ajaxUrl, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
            })
            .then(function (response) {
                return response.json();
            })
            .then(function (res) {
                setLoading(false);
                if (res.success && res.data) {
                    showAlert(res.data.message || 'Application submitted successfully!', 'success');
                    form.reset();
                    if (selectedFileLabel) {
                        selectedFileLabel.style.display = 'none';
                        selectedFileLabel.textContent = '';
                    }
                } else {
                    var errorMsg = (res.data && res.data.message) ? res.data.message : (strings.serverError || 'Submission failed. Please try again.');
                    showAlert(errorMsg, 'error');
                }
            })
            .catch(function () {
                setLoading(false);
                showAlert(strings.serverError || 'Connection error. Please check your internet and try again.', 'error');
            });
        });

        function setLoading(isLoading) {
            if (!submitBtn) return;
            submitBtn.disabled = isLoading;

            var strings = (window.imCareersData && window.imCareersData.strings) || {};
            if (isLoading) {
                if (btnText) btnText.textContent = strings.submitting || 'Submitting...';
                if (btnSpinner) btnSpinner.style.display = 'inline-block';
            } else {
                if (btnText) btnText.textContent = strings.submitBtn || 'Submit Application';
                if (btnSpinner) btnSpinner.style.display = 'none';
            }
        }

        function showAlert(message, type) {
            if (!alertBox) return;
            alertBox.className = 'im-form-alert is-' + type;
            alertBox.innerHTML = message;
            alertBox.style.display = 'block';

            // Scroll into view if needed
            var rect = alertBox.getBoundingClientRect();
            if (rect.top < 0 || rect.bottom > window.innerHeight) {
                alertBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }
        }

        function clearAlert() {
            if (!alertBox) return;
            alertBox.style.display = 'none';
            alertBox.innerHTML = '';
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initCareersApp);
    } else {
        initCareersApp();
    }
})();
