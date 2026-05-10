/* ═══════════════════════════════════════════════════════════════
   百度文库 Mock - Main JavaScript
   ═══════════════════════════════════════════════════════════════ */

// ── Collection Toggle ──────────────────────────────────────────
function toggleCollect(docId) {
    fetch('/api/collect', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ document_id: docId }),
    })
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.success) {
            var btn = document.querySelector('.btn-collect[data-doc-id="' + docId + '"]');
            if (btn) {
                if (data.collected) {
                    btn.classList.add('collected');
                    btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="#ff6600" stroke="#ff6600" stroke-width="2"><path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"/></svg> 已收藏';
                } else {
                    btn.classList.remove('collected');
                    btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"/></svg> 收藏';
                }
            }
            showToast(data.message);
        } else {
            showToast(data.message || '操作失败');
            if (data.message === '请先登录') {
                window.location.href = '/login?next=' + encodeURIComponent(window.location.href);
            }
        }
    })
    .catch(function(err) {
        showToast('网络错误，请稍后重试');
    });
}

// ── Comment Submission ─────────────────────────────────────────
function submitComment(docId) {
    var content = document.getElementById('commentContent').value.trim();
    if (!content) {
        showToast('请输入评论内容');
        return;
    }

    var rating = typeof currentRating !== 'undefined' ? currentRating : 5;

    fetch('/api/comment', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            document_id: docId,
            content: content,
            rating: rating,
        }),
    })
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.success) {
            // Add comment to the list
            var list = document.getElementById('commentsList');
            var noComments = list.querySelector('.no-comments');
            if (noComments) noComments.remove();

            var stars = '';
            for (var i = 0; i < 5; i++) {
                stars += i < data.comment.rating ? '★' : '☆';
            }

            var html = '<div class="comment-item">' +
                '<div class="comment-avatar">' + data.comment.username[0] + '</div>' +
                '<div class="comment-body">' +
                '<div class="comment-header">' +
                '<span class="comment-username">' + data.comment.username + '</span>' +
                '<span class="comment-rating">' + stars + '</span>' +
                '<span class="comment-time">' + data.comment.created_at + '</span>' +
                '</div>' +
                '<p class="comment-content">' + escapeHtml(data.comment.content) + '</p>' +
                '</div></div>';

            list.insertAdjacentHTML('afterbegin', html);
            document.getElementById('commentContent').value = '';
            showToast('评论成功');
        } else {
            showToast(data.message || '评论失败');
        }
    })
    .catch(function(err) {
        showToast('网络错误，请稍后重试');
    });
}

// ── Star Rating Input ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    var starRating = document.getElementById('starRating');
    if (starRating) {
        var stars = starRating.querySelectorAll('.star-btn');
        stars.forEach(function(star) {
            star.addEventListener('click', function() {
                var value = parseInt(this.getAttribute('data-value'));
                if (typeof window.currentRating !== 'undefined') {
                    window.currentRating = value;
                } else {
                    window.currentRating = value;
                }
                stars.forEach(function(s) {
                    var sv = parseInt(s.getAttribute('data-value'));
                    if (sv <= value) {
                        s.classList.add('active');
                    } else {
                        s.classList.remove('active');
                    }
                });
            });

            star.addEventListener('mouseenter', function() {
                var value = parseInt(this.getAttribute('data-value'));
                stars.forEach(function(s) {
                    var sv = parseInt(s.getAttribute('data-value'));
                    if (sv <= value) {
                        s.style.color = '#f39c12';
                    } else {
                        s.style.color = '#ddd';
                    }
                });
            });
        });

        starRating.addEventListener('mouseleave', function() {
            var current = typeof window.currentRating !== 'undefined' ? window.currentRating : 5;
            stars.forEach(function(s) {
                var sv = parseInt(s.getAttribute('data-value'));
                if (sv <= current) {
                    s.style.color = '#f39c12';
                } else {
                    s.style.color = '#ddd';
                }
            });
        });
    }
});

// ── VIP Toggle ─────────────────────────────────────────────────
function toggleVIP() {
    fetch('/api/toggle_vip', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
    })
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.success) {
            showToast(data.is_vip ? '已开通VIP会员' : '已取消VIP会员');
            setTimeout(function() {
                window.location.reload();
            }, 800);
        } else {
            showToast(data.message || '操作失败');
        }
    })
    .catch(function(err) {
        showToast('网络错误，请稍后重试');
    });
}

// ── Toast Notification ─────────────────────────────────────────
function showToast(message) {
    // Remove existing toast
    var existing = document.querySelector('.toast-notification');
    if (existing) existing.remove();

    var toast = document.createElement('div');
    toast.className = 'toast-notification';
    toast.textContent = message;
    toast.style.cssText = 'position:fixed;top:80px;left:50%;transform:translateX(-50%);' +
        'padding:10px 24px;background:rgba(0,0,0,0.75);color:#fff;border-radius:4px;' +
        'font-size:13px;z-index:9999;transition:opacity 0.3s;';
    document.body.appendChild(toast);

    setTimeout(function() {
        toast.style.opacity = '0';
        setTimeout(function() {
            toast.remove();
        }, 300);
    }, 2000);
}

// ── HTML Escape ────────────────────────────────────────────────
function escapeHtml(text) {
    var div = document.createElement('div');
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}

// ── Auto-dismiss flash messages ────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    var flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(function(msg) {
        setTimeout(function() {
            msg.style.opacity = '0';
            msg.style.transition = 'opacity 0.3s';
            setTimeout(function() {
                msg.remove();
            }, 300);
        }, 4000);
    });
});

// ── Dropzone interaction (upload page) ─────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    var dropzone = document.getElementById('dropzone');
    if (dropzone) {
        dropzone.addEventListener('dragover', function(e) {
            e.preventDefault();
            dropzone.style.borderColor = '#4e6ef2';
            dropzone.style.background = '#f0f4ff';
        });

        dropzone.addEventListener('dragleave', function(e) {
            e.preventDefault();
            dropzone.style.borderColor = '#d9d9d9';
            dropzone.style.background = '';
        });

        dropzone.addEventListener('drop', function(e) {
            e.preventDefault();
            dropzone.style.borderColor = '#27ae60';
            dropzone.style.background = '#f0fff0';
            var files = e.dataTransfer.files;
            if (files.length > 0) {
                showToast('已选择文件：' + files[0].name + '（模拟上传）');
                var titleInput = document.getElementById('title');
                if (titleInput && !titleInput.value) {
                    var name = files[0].name.replace(/\.[^/.]+$/, '');
                    titleInput.value = name;
                }
            }
        });

        var chooseBtn = dropzone.querySelector('.btn-choose-file');
        if (chooseBtn) {
            chooseBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                showToast('模拟环境：请直接填写文档信息并提交');
            });
        }
    }
});
