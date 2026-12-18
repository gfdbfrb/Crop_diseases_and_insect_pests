document.addEventListener('DOMContentLoaded', function() {
    const imageInput = document.getElementById('imageInput');
    const previewImage = document.getElementById('previewImage');
    const detectBtn = document.getElementById('detectBtn');
    const resultSection = document.getElementById('resultSection');
    const diseaseInfo = document.getElementById('diseaseInfo');
    const suggestions = document.getElementById('suggestions');
    
    let selectedImage = null;
    
    // 图片预览
    imageInput.addEventListener('change', function(e) {
        if (e.target.files && e.target.files[0]) {
            selectedImage = e.target.files[0];
            const reader = new FileReader();
            
            reader.onload = function(e) {
                previewImage.src = e.target.result;
                previewImage.style.display = 'block';
                detectBtn.disabled = false;
            }
            
            reader.readAsDataURL(selectedImage);
        }
    });
    
    // 拖拽上传
    const uploadArea = document.querySelector('.upload-area');
    
    uploadArea.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadArea.style.borderColor = '#667eea';
        uploadArea.style.backgroundColor = '#f7fafc';
    });
    
    uploadArea.addEventListener('dragleave', function() {
        uploadArea.style.borderColor = '#cbd5e0';
        uploadArea.style.backgroundColor = 'white';
    });
    
    uploadArea.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadArea.style.borderColor = '#cbd5e0';
        uploadArea.style.backgroundColor = 'white';
        
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            selectedImage = e.dataTransfer.files[0];
            const reader = new FileReader();
            
            reader.onload = function(e) {
                previewImage.src = e.target.result;
                previewImage.style.display = 'block';
                detectBtn.disabled = false;
            }
            
            reader.readAsDataURL(selectedImage);
        }
    });
    
    // 开始检测
    detectBtn.addEventListener('click', async function() {
        if (!selectedImage) return;
        
        // 显示加载状态
        detectBtn.innerHTML = '<div class="loading"></div> 检测中...';
        detectBtn.disabled = true;
        
        try {
            // 创建 FormData
            const formData = new FormData();
            formData.append('file', selectedImage);
            
            // 发送请求
            const response = await fetch('/api/detect', {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            
            if (result.code === 0) {
                // 显示结果
                displayResult(result);
            } else {
                alert('检测失败: ' + result.message);
            }
        } catch (error) {
            console.error('Error:', error);
            alert('检测失败，请稍后重试');
        } finally {
            // 恢复按钮状态
            detectBtn.innerHTML = '开始检测';
            detectBtn.disabled = false;
        }
    });
    
    // 显示检测结果
    function displayResult(result) {
        // 显示结果区域
        resultSection.style.display = 'block';
        diseaseInfo.style.display = 'block';
        suggestions.style.display = 'block';
        
        // 显示原始图片
        const originalImage = document.getElementById('originalImage');
        originalImage.src = URL.createObjectURL(selectedImage);
        
        // 显示病斑标记
        const maskImage = document.getElementById('maskImage');
        maskImage.src = 'data:image/png;base64,' + result.mask_base64;
        
        // 显示检测信息
        document.getElementById('diseaseType').textContent = result.disease;
        document.getElementById('confidence').textContent = (result.confidence * 100).toFixed(2) + '%';
        document.getElementById('healthLevel').textContent = result.health_level;
        document.getElementById('healthScore').textContent = (result.health_score * 100).toFixed(2) + '%';
        document.getElementById('lesionRatio').textContent = (result.lesion_area_ratio * 100).toFixed(2) + '%';
        
        // 显示病害详情
        document.getElementById('diseaseTitle').textContent = result.disease;
        document.getElementById('symptoms').textContent = result.disease_info.symptoms || '';
        document.getElementById('severity').textContent = result.disease_info.severity === 'high' ? '高' : result.disease_info.severity === 'medium' ? '中' : '低';
        document.getElementById('urgency').textContent = result.disease_info.urgency || '';
        document.getElementById('control').textContent = result.disease_info.control || '';
        
        // 显示防治建议
        const suggestionList = document.getElementById('suggestionList');
        suggestionList.innerHTML = '';
        
        result.suggestions.forEach(suggestion => {
            const li = document.createElement('li');
            li.textContent = suggestion;
            suggestionList.appendChild(li);
        });
        
        // 滚动到结果区域
        resultSection.scrollIntoView({ behavior: 'smooth' });
    }
});