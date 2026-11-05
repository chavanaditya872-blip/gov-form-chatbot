/**
 * GovForm Assistant - Authentication JavaScript
 * Handles user registration, login, and profile management
 */

// ============ Registration ============

/**
 * Handle user registration
 */
async function handleRegistration(event) {
    event.preventDefault();
    
    const formData = {
        username: document.getElementById('username')?.value,
        email: document.getElementById('email')?.value,
        password: document.getElementById('password')?.value,
        full_name: document.getElementById('fullName')?.value,
        phone_number: document.getElementById('phone')?.value,
        preferred_language: document.getElementById('language')?.value || 'en'
    };
    
    // Validate passwords match
    const confirmPassword = document.getElementById('confirmPassword')?.value;
    if (confirmPassword && formData.password !== confirmPassword) {
        showToast('Passwords do not match', 'danger');
        return;
    }
    
    // Validate password strength
    if (!validatePasswordStrength(formData.password)) {
        showToast('Password must be at least 8 characters with uppercase, lowercase, number, and special character', 'warning');
        return;
    }
    
    const registerButton = document.getElementById('registerButton');
    registerButton.disabled = true;
    registerButton.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Creating Account...';
    
    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // Store token and user data
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('user', JSON.stringify(data.user));
            
            showToast('Registration successful!', 'success');
            
            // Redirect to dashboard
            setTimeout(() => navigateTo('/dashboard'), 1000);
        } else {
            showToast(data.error || 'Registration failed', 'danger');
        }
    } catch (error) {
        showToast('Registration failed. Please try again.', 'danger');
        console.error('Registration error:', error);
    } finally {
        registerButton.disabled = false;
        registerButton.innerHTML = '<i class="fas fa-user-plus me-2"></i>Create Account';
    }
}

/**
 * Handle user login
 */
async function handleLogin(event) {
    event.preventDefault();
    
    const username = document.getElementById('username')?.value;
    const password = document.getElementById('password')?.value;
    const rememberMe = document.getElementById('rememberMe')?.checked || false;
    
    const loginButton = document.getElementById('loginButton');
    loginButton.disabled = true;
    loginButton.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Logging in...';
    
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('user', JSON.stringify(data.user));
            
            if (rememberMe) {
                localStorage.setItem('remember_me', 'true');
            }
            
            showToast('Login successful!', 'success');
            
            setTimeout(() => navigateTo('/dashboard'), 500);
        } else {
            showToast(data.error || 'Invalid credentials', 'danger');
        }
    } catch (error) {
        showToast('Login failed. Please try again.', 'danger');
        console.error('Login error:', error);
    } finally {
        loginButton.disabled = false;
        loginButton.innerHTML = '<i class="fas fa-sign-in-alt me-2"></i>Login';
    }
}

/**
 * Handle forgot password
 */
async function handleForgotPassword(event) {
    event.preventDefault();
    
    const email = document.getElementById('resetEmail')?.value;
    
    try {
        const response = await fetch('/api/auth/forgot-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast(data.message || 'Password reset link sent', 'success');
            bootstrap.Modal.getInstance(document.getElementById('forgotPasswordModal'))?.hide();
        } else {
            showToast(data.error || 'Failed to send reset link', 'danger');
        }
    } catch (error) {
        showToast('Failed to process request', 'danger');
        console.error('Forgot password error:', error);
    }
}

/**
 * Handle password reset
 */
async function handlePasswordReset(event) {
    event.preventDefault();
    
    const token = document.getElementById('resetToken')?.value;
    const newPassword = document.getElementById('newPassword')?.value;
    
    if (!validatePasswordStrength(newPassword)) {
        showToast('Password must meet strength requirements', 'warning');
        return;
    }
    
    try {
        const response = await fetch('/api/auth/reset-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token, new_password: newPassword })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast('Password reset successful!', 'success');
            setTimeout(() => navigateTo('/login'), 1000);
        } else {
            showToast(data.error || 'Failed to reset password', 'danger');
        }
    } catch (error) {
        showToast('Failed to reset password', 'danger');
        console.error('Password reset error:', error);
    }
}

/**
 * Validate password strength
 */
function validatePasswordStrength(password) {
    if (password.length < 8) return false;
    if (!/[A-Z]/.test(password)) return false;
    if (!/[a-z]/.test(password)) return false;
    if (!/\d/.test(password)) return false;
    if (!/[!@#$%^&*(),.?":{}|<>]/.test(password)) return false;
    return true;
}

/**
 * Toggle password visibility
 */
function togglePassword(inputId, iconId) {
    const input = document.getElementById(inputId);
    const icon = document.getElementById(iconId);
    
    if (input.type === 'password') {
        input.type = 'text';
        icon.className = 'fas fa-eye-slash';
    } else {
        input.type = 'password';
        icon.className = 'fas fa-eye';
    }
}

/**
 * Load user profile
 */
async function loadUserProfile() {
    try {
        const data = await apiRequest('/auth/profile');
        
        // Update profile fields
        document.getElementById('profileName').textContent = data.full_name;
        document.getElementById('profileEmail').textContent = data.email;
        document.getElementById('profilePhone').textContent = data.phone_number || 'Not provided';
        document.getElementById('profileAddress').textContent = data.address || 'Not provided';
        
        return data;
    } catch (error) {
        console.error('Failed to load profile:', error);
        return null;
    }
}

/**
 * Update user profile
 */
async function updateUserProfile(event) {
    event.preventDefault();
    
    const profileData = {
        full_name: document.getElementById('editName')?.value,
        phone_number: document.getElementById('editPhone')?.value,
        address: document.getElementById('editAddress')?.value,
        city: document.getElementById('editCity')?.value,
        state: document.getElementById('editState')?.value,
        pincode: document.getElementById('editPincode')?.value
    };
    
    try {
        const data = await apiRequest('/auth/profile', {
            method: 'PUT',
            body: JSON.stringify(profileData)
        });
        
        showToast('Profile updated successfully', 'success');
        bootstrap.Modal.getInstance(document.getElementById('editProfileModal'))?.hide();
        
        // Update localStorage
        localStorage.setItem('user', JSON.stringify(data.user));
        
        // Reload profile
        loadUserProfile();
    } catch (error) {
        showToast('Failed to update profile', 'danger');
        console.error('Profile update error:', error);
    }
}

/**
 * Delete user account
 */
async function deleteUserAccount() {
    const confirmed = await confirmAction('Are you sure you want to delete your account? This action cannot be undone.');
    
    if (!confirmed) return;
    
    try {
        await apiRequest('/auth/delete-account', { method: 'DELETE' });
        
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        
        showToast('Account deleted successfully', 'success');
        setTimeout(() => navigateTo('/'), 1000);
    } catch (error) {
        showToast('Failed to delete account', 'danger');
        console.error('Delete account error:', error);
    }
}

// ============ Event Listeners ============

document.addEventListener('DOMContentLoaded', function() {
    // Registration form
    document.getElementById('registerForm')?.addEventListener('submit', handleRegistration);
    
    // Login form
    document.getElementById('loginForm')?.addEventListener('submit', handleLogin);
    
    // Forgot password form
    document.getElementById('forgotPasswordForm')?.addEventListener('submit', handleForgotPassword);
    
    // Reset password form
    document.getElementById('resetPasswordForm')?.addEventListener('submit', handlePasswordReset);
    
    // Edit profile form
    document.getElementById('editProfileForm')?.addEventListener('submit', updateUserProfile);
    
    // Delete account button
    document.getElementById('deleteAccountBtn')?.addEventListener('click', deleteUserAccount);
    
    // Password strength indicator
    document.getElementById('password')?.addEventListener('input', function() {
        updatePasswordStrengthIndicator(this.value);
    });
});

/**
 * Update password strength indicator
 */
function updatePasswordStrengthIndicator(password) {
    const indicator = document.getElementById('passwordStrength');
    if (!indicator) return;
    
    let strength = 0;
    if (password.length >= 8) strength++;
    if (/[A-Z]/.test(password) && /[a-z]/.test(password)) strength++;
    if (/\d/.test(password)) strength++;
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) strength++;
    
    indicator.className = 'password-strength mt-2';
    
    if (strength <= 2) {
        indicator.classList.add('strength-weak');
    } else if (strength === 3) {
        indicator.classList.add('strength-medium');
    } else {
        indicator.classList.add('strength-strong');
    }
}