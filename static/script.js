document.addEventListener('DOMContentLoaded', () => {
    // 1. File Upload Image Preview Handler
    const imageInput = document.getElementById('imageInput');
    const previewContainer = document.getElementById('previewContainer');
    const imagePreview = document.getElementById('imagePreview');
    const uploadSlip = document.getElementById('uploadSlip');

    if (imageInput && previewContainer && imagePreview) {
        imageInput.addEventListener('change', function(event) {
            const file = event.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    imagePreview.src = e.target.result;
                    previewContainer.style.display = 'block';
                    
                    // Hide original instruction text to emphasize the visual preview
                    const textEl = uploadSlip.querySelector('.upload-slip-text');
                    if (textEl) {
                        textEl.style.display = 'none';
                    }
                };
                reader.readAsDataURL(file);
            } else {
                imagePreview.src = '';
                previewContainer.style.display = 'none';
                
                const textEl = uploadSlip.querySelector('.upload-slip-text');
                if (textEl) {
                    textEl.style.display = 'block';
                }
            }
        });
    }

    // 2. Safe Analytics Fetch (keeps legacy route capability without breaking console)
    fetch('/analytics')
        .then(res => {
            if (res.ok) return res.json();
            throw new Error('Endpoint inactive');
        })
        .then(data => {
            console.log("Analytics:", data);
        })
        .catch(err => {
            // Silently catch endpoint issues since Flask lacks this route
            console.info("Analytics ledger route currently inactive.");
        });
});