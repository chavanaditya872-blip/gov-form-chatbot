/**
 * GovForm Assistant - Forms JavaScript
 * Handles form selection, display, and management
 */

// ============ Form Selection ============

/**
 * Load all available forms
 */
async function loadForms(category = null, searchTerm = '') {
    const container = document.getElementById('formsContainer');
    const loadingIndicator = document.getElementById('loadingForms');
    
    if (loadingIndicator) {
        loadingIndicator.style.display = 'block';
    }
    
    try {
        let url = '/forms';
        const params = [];
        
        if (category) params.push(`category=${category}`);
        if (searchTerm) params.push(`search=${searchTerm}`);
        
        if (params.length > 0) {
            url += '?' + params.join('&');
        }
        
        const data = await apiRequest(url);
        
        if (loadingIndicator) {
            loadingIndicator.style.display = 'none';
        }
        
        displayForms(data.forms);
    } catch (error) {
        console.error('Load forms error:', error);
        
        if (loadingIndicator) {
            loadingIndicator.innerHTML = `
                <i class="fas fa-exclamation-circle fa-3x text-danger mb-3"></i>
                <p>Failed to load forms</p>
                <button class="btn btn-primary" onclick="loadForms()">Retry</button>
            `;
        }
    }
}

/**
 * Display forms in container
 */
function displayForms(forms) {
    const container = document.getElementById('formsContainer');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (forms.length === 0) {
        container.innerHTML = `
            <div class="text-center py-5">
                <i class="fas fa-file-alt fa-3x text-muted mb-3"></i>
                <p>No forms found</p>
            </div>
        `;
        return;
    }
    
    // Group forms by category
    const categories = {};
    forms.forEach(form => {
        if (!categories[form.category]) {
            categories[form.category] = [];
        }
        categories[form.category].push(form);
    });
    
    // Display forms by category
    Object.keys(categories).forEach(category => {
        const categorySection = document.createElement('div');
        categorySection.className = 'category-section mb-4';
        
        const categoryTitle = document.createElement('h4');
        categoryTitle.className = 'category-title mb-3';
        categoryTitle.innerHTML = `<i class="fas fa-folder me-2"></i>${category}`;
        categorySection.appendChild(categoryTitle);
        
        const row = document.createElement('div');
        row.className = 'row';
        
        categories[category].forEach(form => {
            const col = document.createElement('div');
            col.className = 'col-md-4 col-sm-6 mb-4';
            
            const card = createFormCard(form);
            col.appendChild(card);
            row.appendChild(col);
        });
        
        categorySection.appendChild(row);
        container.appendChild(categorySection);
    });
}

/**
 * Create form card element
 */
function createFormCard(form) {
    const card = document.createElement('div');
    card.className = 'card form-card h-100';
    card.id = `form-${form.id}`;
    card.onclick = () => selectForm(form);
    
    const icon = getFormIcon(form.category);
    const feeBadge = form.requires_payment ? 
        `<span class="form-category-badge bg-warning">₹${form.fee_amount}</span>` :
        `<span class="form-category-badge bg-success">Free</span>`;
    
    card.innerHTML = `
        <div class="card-body">
            ${feeBadge}
            <div class="form-icon">
                <i class="fas ${icon}"></i>
            </div>
            <h5 class="card-title mb-2">${form.form_name}</h5>
            <p class="card-text text-muted mb-2">
                <small><i class="fas fa-building me-1"></i>${form.department}</small>
            </p>
            <p class="card-text mb-2">${form.description || 'No description available'}</p>
            ${form.processing_time ? 
                `<p class="card-text"><small class="text-muted">
                    <i class="fas fa-clock me-1"></i>${form.processing_time}
                </small></p>` : ''}
        </div>
    `;
    
    return card;
}

/**
 * Get form icon based on category
 */
function getFormIcon(category) {
    const icons = {
        'Tax': 'fa-file-invoice',
        'Identity': 'fa-id-card',
        'Travel': 'fa-passport',
        'Transport': 'fa-car',
        'Election': 'fa-vote-yea',
        'Certificate': 'fa-certificate',
        'Education': 'fa-graduation-cap',
        'Scheme': 'fa-hand-holding-heart'
    };
    return icons[category] || 'fa-file';
}

/**
 * Select form and show details
 */
function selectForm(form) {
    // Remove previous selection
    document.querySelectorAll('.form-card').forEach(card => {
        card.classList.remove('selected');
    });
    
    // Add selection to current form
    document.getElementById(`form-${form.id}`)?.classList.add('selected');
    
    // Show form details
    showFormDetails(form);
}

/**
 * Show form details modal
 */
function showFormDetails(form) {
    const modalHtml = `
        <div class="modal fade" id="formDetailsModal" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">${form.form_name}</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <div class="row">
                            <div class="col-md-6">
                                <h6>Department</h6>
                                <p>${form.department}</p>
                                
                                <h6>Category</h6>
                                <p>${form.category}</p>
                                
                                <h6>Description</h6>
                                <p>${form.description || 'No description available'}</p>
                            </div>
                            <div class="col-md-6">
                                <h6>Fee</h6>
                                <p>${form.requires_payment ? `₹${form.fee_amount}` : 'Free'}</p>
                                
                                ${form.processing_time ? `
                                    <h6>Processing Time</h6>
                                    <p>${form.processing_time}</p>
                                ` : ''}
                                
                                ${form.validity_period ? `
                                    <h6>Validity Period</h6>
                                    <p>${form.validity_period}</p>
                                ` : ''}
                                
                                ${form.official_website ? `
                                    <h6>Official Website</h6>
                                    <p><a href="${form.official_website}" target="_blank">${form.official_website}</a></p>
                                ` : ''}
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                        <button type="button" class="btn btn-primary" onclick="startApplication(${form.id})">
                            <i class="fas fa-play me-2"></i>Start Application
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal
    document.getElementById('formDetailsModal')?.remove();
    
    // Add new modal
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('formDetailsModal'));
    modal.show();
}

/**
 * Start application for selected form
 */
function startApplication(formId) {
    navigateTo(`/chatbot/${formId}`);
}

// ============ Application Management ============

/**
 * Load user applications
 */
async function loadUserApplications() {
    const container = document.getElementById('applicationsList');
    
    try {
        const data = await apiRequest('/auth/applications');
        
        if (data.applications.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted py-5">
                    <i class="fas fa-file-alt fa-3x mb-3"></i>
                    <p>No applications yet</p>
                </div>
            `;
            return;
        }
        
        container.innerHTML = '';
        
        data.applications.forEach(app => {
            const card = createApplicationCard(app);
            container.appendChild(card);
        });
        
        updateApplicationStats(data.applications);
    } catch (error) {
        console.error('Load applications error:', error);
    }
}

/**
 * Create application card
 */
function createApplicationCard(application) {
    const card = document.createElement('div');
    card.className = 'application-card';
    
    const statusClass = getStatusClass(application.status);
    
    card.innerHTML = `
        <div class="d-flex justify-content-between align-items-start">
            <div>
                <h6 class="mb-1">Application #${application.application_number || application.id}</h6>
                <p class="text-muted mb-2">Form ID: ${application.form_id}</p>
                <span class="status-badge ${statusClass}">${application.status}</span>
            </div>
            <div>
                <button class="btn btn-sm btn-outline-primary" onclick="viewApplication(${application.id})">
                    <i class="fas fa-eye"></i>
                </button>
                ${application.status !== 'submitted' ? `
                    <button class="btn btn-sm btn-outline-success" onclick="continueApplication(${application.id})">
                        <i class="fas fa-play"></i>
                    </button>
                ` : ''}
            </div>
        </div>
        <small class="text-muted">
            <i class="fas fa-clock me-1"></i>
            ${formatDateTime(application.updated_at)}
        </small>
    `;
    
    return card;
}

/**
 * Get status class
 */
function getStatusClass(status) {
    const classes = {
        'draft': 'status-draft',
        'in_progress': 'status-in-progress',
        'pending_review': 'status-pending-review',
        'submitted': 'status-submitted',
        'approved': 'status-approved',
        'rejected': 'status-rejected'
    };
    return classes[status] || 'status-draft';
}

/**
 * Update application statistics
 */
function updateApplicationStats(applications) {
    const total = applications.length;
    const inProgress = applications.filter(a => a.status === 'in_progress').length;
    const completed = applications.filter(a => a.is_complete).length;
    const submitted = applications.filter(a => a.status === 'submitted').length;
    
    document.getElementById('totalApplications').textContent = total;
    document.getElementById('inProgressApplications').textContent = inProgress;
    document.getElementById('completedApplications').textContent = completed;
    document.getElementById('submittedApplications').textContent = submitted;
}

/**
 * View application details
 */
function viewApplication(applicationId) {
    navigateTo(`/application/${applicationId}`);
}

/**
 * Continue application
 */
function continueApplication(applicationId) {
    navigateTo(`/chatbot/${applicationId}`);
}

// ============ Document Upload ============

/**
 * Handle document upload
 */
async function uploadDocument(applicationId, file, documentTypeId = null) {
    const formData = new FormData();
    formData.append('file', file);
    
    if (documentTypeId) {
        formData.append('document_type_id', documentTypeId);
    }
    
    try {
        const response = await fetch(`/api/applications/${applicationId}/documents`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast('Document uploaded successfully', 'success');
            return data;
        } else {
            showToast(data.error || 'Upload failed', 'danger');
            return null;
        }
    } catch (error) {
        console.error('Upload error:', error);
        showToast('Upload failed', 'danger');
        return null;
    }
}

/**
 * Initialize file upload area
 */
function initUploadArea() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    
    if (!uploadArea || !fileInput) return;
    
    uploadArea.addEventListener('click', () => fileInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });
    
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFileSelection(fileInput.files[0]);
        }
    });
}

/**
 * Handle file selection
 */
function handleFileSelection(file) {
    // Validate file
    const maxSize = 5 * 1024 * 1024; // 5MB
    const allowedTypes = ['pdf', 'jpg', 'jpeg', 'png', 'gif'];
    
    const extension = getFileExtension(file.name);
    
    if (!allowedTypes.includes(extension)) {
        showToast(`Invalid file type. Allowed: ${allowedTypes.join(', ')}`, 'danger');
        return;
    }
    
    if (file.size > maxSize) {
        showToast('File size must not exceed 5MB', 'danger');
        return;
    }
    
    // Display file info
    const fileInfo = document.getElementById('fileInfo');
    if (fileInfo) {
        fileInfo.innerHTML = `
            <div class="document-item">
                <div>
                    <strong>${getFileIcon(file.name)} ${file.name}</strong>
                    <small class="text-muted d-block">${formatFileSize(file.size)}</small>
                </div>
                <button class="btn btn-sm btn-outline-danger" onclick="removeSelectedFile()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;
    }
    
    // Store selected file
    window.selectedFile = file;
}

/**
 * Remove selected file
 */
function removeSelectedFile() {
    window.selectedFile = null;
    document.getElementById('fileInfo').innerHTML = '';
    document.getElementById('fileInput').value = '';
}

// ============ Event Listeners ============

document.addEventListener('DOMContentLoaded', function() {
    // Load forms if on form selection page
    if (document.getElementById('formsContainer')) {
        loadForms();
    }
    
    // Load applications if on dashboard
    if (document.getElementById('applicationsList')) {
        loadUserApplications();
    }
    
    // Initialize upload area
    initUploadArea();
    
    // Search functionality
    const searchInput = document.getElementById('searchInput');
    searchInput?.addEventListener('input', debounce(function() {
        loadForms(null, this.value);
    }, 500));
});