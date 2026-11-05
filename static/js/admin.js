/**
 * GovForm Assistant - Admin JavaScript
 * Handles admin panel functionality
 */

// ============ Admin Authentication ============

/**
 * Handle admin login
 */
async function handleAdminLogin(event) {
    event.preventDefault();
    
    const username = document.getElementById('adminUsername')?.value;
    const password = document.getElementById('adminPassword')?.value;
    
    try {
        const response = await fetch('/api/admin/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            localStorage.setItem('admin_token', data.access_token);
            navigateTo('/admin/dashboard');
        } else {
            showToast(data.error || 'Login failed', 'danger');
        }
    } catch (error) {
        showToast('Login failed', 'danger');
        console.error('Admin login error:', error);
    }
}

// ============ Dashboard ============

/**
 * Load dashboard statistics
 */
async function loadDashboardStats() {
    try {
        const data = await apiRequest('/admin/stats', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('admin_token')}` }
        });
        
        document.getElementById('totalUsers').textContent = data.total_users;
        document.getElementById('totalForms').textContent = data.total_forms;
        document.getElementById('pendingApplications').textContent = data.pending_applications;
        document.getElementById('completedApplications').textContent = data.completed_today;
    } catch (error) {
        console.error('Load stats error:', error);
    }
}

/**
 * Load recent applications
 */
async function loadRecentApplications() {
    try {
        const data = await apiRequest('/admin/applications/recent', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('admin_token')}` }
        });
        
        const tbody = document.getElementById('recentApplications');
        tbody.innerHTML = '';
        
        data.applications.forEach(app => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${app.application_number}</td>
                <td>${app.user_name}</td>
                <td>${app.form_name}</td>
                <td><span class="admin-badge admin-badge-info">${app.status}</span></td>
                <td>${formatDate(app.created_at)}</td>
            `;
            tbody.appendChild(row);
        });
    } catch (error) {
        console.error('Load applications error:', error);
    }
}

// ============ Form Management ============

/**
 * Load all forms for admin
 */
async function loadAdminForms() {
    try {
        const data = await apiRequest('/admin/forms', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('admin_token')}` }
        });
        
        const container = document.getElementById('formsList');
        container.innerHTML = '';
        
        data.forms.forEach(form => {
            const item = createAdminFormItem(form);
            container.appendChild(item);
        });
    } catch (error) {
        console.error('Load forms error:', error);
    }
}

/**
 * Create admin form item
 */
function createAdminFormItem(form) {
    const item = document.createElement('div');
    item.className = 'form-list-item';
    
    item.innerHTML = `
        <div class="d-flex justify-content-between align-items-center">
            <div>
                <h5 class="mb-1">${form.form_name}</h5>
                <p class="text-muted mb-1">
                    <strong>Code:</strong> ${form.form_code} | 
                    <strong>Dept:</strong> ${form.department}
                </p>
                <span class="admin-badge admin-badge-info">${form.category}</span>
                ${form.is_active ? 
                    '<span class="admin-badge admin-badge-success">Active</span>' : 
                    '<span class="admin-badge admin-badge-danger">Inactive</span>'}
            </div>
            <div>
                <button class="btn btn-sm btn-outline-primary" onclick="editForm(${form.id})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn btn-sm btn-outline-info" onclick="manageFields(${form.id})">
                    <i class="fas fa-list"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" onclick="deleteForm(${form.id})">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `;
    
    return item;
}

/**
 * Save form
 */
async function saveForm() {
    const formId = document.getElementById('formId').value;
    
    const formData = {
        form_code: document.getElementById('formCode').value,
        form_name: document.getElementById('formName').value,
        department: document.getElementById('department').value,
        category: document.getElementById('category').value,
        description: document.getElementById('description').value,
        official_website: document.getElementById('officialWebsite').value,
        fee_amount: parseFloat(document.getElementById('feeAmount').value) || 0,
        processing_time: document.getElementById('processingTime').value,
        requires_payment: document.getElementById('requiresPayment').checked
    };
    
    const url = formId ? `/admin/forms/${formId}` : '/admin/forms';
    const method = formId ? 'PUT' : 'POST';
    
    try {
        const data = await apiRequest(url, {
            method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('admin_token')}`
            },
            body: JSON.stringify(formData)
        });
        
        showToast('Form saved successfully', 'success');
        bootstrap.Modal.getInstance(document.getElementById('addFormModal'))?.hide();
        loadAdminForms();
    } catch (error) {
        showToast('Failed to save form', 'danger');
        console.error('Save form error:', error);
    }
}

/**
 * Delete form
 */
async function deleteForm(formId) {
    const confirmed = await confirmAction('Are you sure you want to delete this form?');
    
    if (!confirmed) return;
    
    try {
        await apiRequest(`/admin/forms/${formId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('admin_token')}`
            }
        });
        
        showToast('Form deleted successfully', 'success');
        loadAdminForms();
    } catch (error) {
        showToast('Failed to delete form', 'danger');
        console.error('Delete form error:', error);
    }
}

// ============ User Management ============

/**
 * Load users for admin
 */
async function loadAdminUsers(search = '', filter = 'all') {
    let url = '/admin/users?';
    if (search) url += `search=${search}&`;
    if (filter !== 'all') url += `filter=${filter}`;
    
    try {
        const data = await apiRequest(url, {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('admin_token')}` }
        });
        
        const container = document.getElementById('usersList');
        container.innerHTML = '';
        
        data.users.forEach(user => {
            const card = createAdminUserCard(user);
            container.appendChild(card);
        });
    } catch (error) {
        console.error('Load users error:', error);
    }
}

/**
 * Create admin user card
 */
function createAdminUserCard(user) {
    const card = document.createElement('div');
    card.className = 'user-card';
    
    const initial = user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U';
    
    card.innerHTML = `
        <div class="d-flex justify-content-between align-items-center">
            <div class="d-flex align-items-center">
                <div class="user-avatar me-3">${initial}</div>
                <div>
                    <h6 class="mb-1">${user.full_name}</h6>
                    <p class="text-muted mb-1">${user.email}</p>
                    <small class="text-muted">@${user.username}</small>
                </div>
            </div>
            <div class="text-end">
                <span class="admin-badge ${user.is_active ? 'admin-badge-success' : 'admin-badge-danger'}">
                    ${user.is_active ? 'Active' : 'Inactive'}
                </span>
                <div class="mt-2">
                    <button class="btn btn-sm btn-outline-primary" onclick="viewUser(${user.id})">
                        <i class="fas fa-eye"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-warning" onclick="toggleUserStatus(${user.id}, ${!user.is_active})">
                        <i class="fas fa-${user.is_active ? 'ban' : 'check'}"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteUser(${user.id})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `;
    
    return card;
}

/**
 * Toggle user status
 */
async function toggleUserStatus(userId, newStatus) {
    try {
        await apiRequest(`/admin/users/${userId}/status`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('admin_token')}`
            },
            body: JSON.stringify({ is_active: newStatus })
        });
        
        showToast('User status updated', 'success');
        loadAdminUsers();
    } catch (error) {
        showToast('Failed to update user', 'danger');
        console.error('Toggle user error:', error);
    }
}

/**
 * Delete user
 */
async function deleteUser(userId) {
    const confirmed = await confirmAction('Are you sure you want to delete this user?');
    
    if (!confirmed) return;
    
    try {
        await apiRequest(`/admin/users/${userId}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('admin_token')}`
            }
        });
        
        showToast('User deleted successfully', 'success');
        loadAdminUsers();
    } catch (error) {
        showToast('Failed to delete user', 'danger');
        console.error('Delete user error:', error);
    }
}

// ============ Statistics ============

/**
 * Load statistics
 */
async function loadStatistics() {
    try {
        const data = await apiRequest('/admin/statistics', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('admin_token')}` }
        });
        
        updateSummaryStats(data.summary);
        createCategoryChart(data.by_category);
        createTimeChart(data.by_time);
        createStatusChart(data.by_status);
        displayTopForms(data.top_forms);
    } catch (error) {
        console.error('Load statistics error:', error);
    }
}

/**
 * Update summary statistics
 */
function updateSummaryStats(summary) {
    document.getElementById('totalUsersStat').textContent = summary.total_users;
    document.getElementById('totalApplicationsStat').textContent = summary.total_applications;
    document.getElementById('successRateStat').textContent = summary.success_rate + '%';
    document.getElementById('activeUsersStat').textContent = summary.active_users;
}

// ============ Event Listeners ============

document.addEventListener('DOMContentLoaded', function() {
    // Admin login form
    document.getElementById('adminLoginForm')?.addEventListener('submit', handleAdminLogin);
    
    // Dashboard
    if (document.getElementById('totalUsers')) {
        loadDashboardStats();
        loadRecentApplications();
    }
    
    // Forms management
    if (document.getElementById('formsList')) {
        loadAdminForms();
    }
    
    // User management
    if (document.getElementById('usersList')) {
        loadAdminUsers();
        
        document.getElementById('searchUsers')?.addEventListener('input', debounce(function() {
            loadAdminUsers(this.value, document.getElementById('filterStatus').value);
        }, 500));
        
        document.getElementById('filterStatus')?.addEventListener('change', function() {
            loadAdminUsers(document.getElementById('searchUsers').value, this.value);
        });
    }
    
    // Statistics
    if (document.getElementById('totalUsersStat')) {
        loadStatistics();
    }
});