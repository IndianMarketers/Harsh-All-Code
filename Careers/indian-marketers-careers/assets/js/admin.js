/**
 * Indian Marketers Careers - Admin JavaScript Controller
 */

jQuery(document).ready(function ($) {
    'use strict';

    // Bulk selection checkbox toggle
    $('#cb-select-all').on('change', function () {
        var isChecked = $(this).is(':checked');
        $('input[name="application_ids[]"]').prop('checked', isChecked);
    });

    // AJAX Quick Status Change
    $('.im-status-select').on('change', function () {
        var $select = $(this);
        var appId = $select.data('id');
        var newStatus = $select.val();

        $select.addClass('is-updating').prop('disabled', true);

        $.ajax({
            url: imCareersAdmin.ajaxUrl,
            type: 'POST',
            dataType: 'json',
            data: {
                action: 'im_careers_update_status',
                id: appId,
                status: newStatus,
                nonce: imCareersAdmin.nonce
            },
            success: function (res) {
                $select.removeClass('is-updating').prop('disabled', false);
                if (!res.success) {
                    alert(imCareersAdmin.strings.error || 'Failed to update status.');
                }
            },
            error: function () {
                $select.removeClass('is-updating').prop('disabled', false);
                alert(imCareersAdmin.strings.error || 'Network error while updating status.');
            }
        });
    });
});
