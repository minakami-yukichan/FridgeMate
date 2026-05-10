<template>
  <view class="login-container">
    <view class="card">
      <!-- Title Area -->
      <view class="title-area">
        <text class="title">{{ isLoginMode ? $t('login.welcomeLogin') : $t('login.welcomeRegister') }}</text>
        <text class="subtitle">{{ isLoginMode ? $t('login.descLogin') : $t('login.descRegister') }}</text>
      </view>

      <!-- Form Area -->
      <view class="form-area">
        <view class="input-item">
          <text class="label">{{ $t('login.username') }}</text>
          <input
            class="input"
            type="text"
            v-model="form.username"
            :placeholder="$t('login.placeholderUsername')"
            placeholder-style="color: #c0c4cc"
          />
        </view>

        <view class="input-item" v-if="!isLoginMode">
          <text class="label">{{ $t('login.email') }}</text>
          <input
            class="input"
            type="text"
            v-model="form.email"
            :placeholder="$t('login.placeholderEmail')"
            placeholder-style="color: #c0c4cc"
          />
        </view>

        <view class="input-item">
          <text class="label">{{ $t('login.password') }}</text>
          <input
            class="input"
            type="password"
            v-model="form.password"
            :placeholder="$t('login.placeholderPassword')"
            placeholder-style="color: #c0c4cc"
          />
        </view>
      </view>

      <!-- Inline Error Message -->
      <view class="error-msg-area" v-if="errorMsg">
        <text class="error-text">⚠️ {{ errorMsg }}</text>
      </view>

      <!-- Submit Button -->
      <view class="action-area">
        <button class="submit-btn" :loading="submitting" @click="handleSubmit">
          {{ isLoginMode ? $t('login.btnLogin') : $t('login.btnRegister') }}
        </button>

        <!-- Toggle login/register mode -->
        <view class="toggle-mode" @click="toggleMode">
          <text class="toggle-text">
            {{ isLoginMode ? $t('login.toggleRegister') : $t('login.toggleLogin') }}
          </text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, reactive } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';
import { useUserStore } from '../../store/user';

const userStore = useUserStore();
const { t } = useI18n();

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.login') });
});

// UI State
const isLoginMode = ref(true);
const submitting = ref(false);
const errorMsg = ref('');

// Form Data
const form = reactive({
  username: '',
  password: '',
  email: ''
});

// Toggle mode
const toggleMode = () => {
  isLoginMode.value = !isLoginMode.value;
  errorMsg.value = ''; // Clear error on switch
  if (isLoginMode.value) {
    form.email = '';
  }
};

// Handle Form Submission
const handleSubmit = async () => {
  errorMsg.value = ''; // Reset error

  if (!form.username || form.username.length < 2 || form.username.length > 20) {
    errorMsg.value = t('login.errorUsernameLength');
    return;
  }

  if (!form.password || form.password.length < 6 || form.password.length > 32) {
    errorMsg.value = t('login.errorPasswordLength');
    return;
  }

  try {
    submitting.value = true;
    if (isLoginMode.value) {
      // Login API
      const res = await http.post('/api/user/login', {
        username: form.username,
        password: form.password
      });

      userStore.setLoginData(res);
      uni.showToast({ title: t('login.successLogin'), icon: 'success' });

      setTimeout(() => {
        uni.reLaunch({ url: '/pages/index/index' });
      }, 1000);
    } else {
      // Register API
      const payload = {
        username: form.username,
        password: form.password
      };

      if (form.email && form.email.trim() !== '') {
        payload.email = form.email.trim();
      }

      await http.post('/api/user/register', payload);

      uni.showToast({ title: t('login.successRegister'), icon: 'success' });
      setTimeout(() => {
        isLoginMode.value = true;
        errorMsg.value = '';
      }, 1000);
    }
  } catch (err) {
    // API errors (like wrong password) will be caught here
    let msg = err.message || (isLoginMode.value ? t('login.errorLoginFailed') : t('login.errorRegisterFailed'));

    // Technical message mapping
    if (msg.toLowerCase().includes('unauthorized')) {
      msg = t('login.errorInvalidCredentials');
    } else if (msg.toLowerCase().includes('already exists')) {
      msg = t('login.errorUsernameTaken');
    } else if (msg.toLowerCase().includes('not found')) {
      msg = t('login.errorUserNotFound');
    }
    
    errorMsg.value = msg;
  } finally {
    submitting.value = false;
  }
};
</script>

<style lang="scss" scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  padding: 24px;
  background: linear-gradient(135deg, #fff5f5 0%, #fff 100%);

  .card {
    width: 100%;
    max-width: 400px;
    background-color: #ffffff;
    border-radius: $uni-border-radius-lg;
    padding: 32px 24px;
    box-shadow: 0 10px 25px rgba(255, 107, 107, 0.08);
    border: 1px solid rgba(255, 107, 107, 0.05);

    .title-area {
      margin-bottom: 32px;
      text-align: center;

      .title {
        display: block;
        font-size: 24px;
        font-weight: 700;
        color: #333333;
        margin-bottom: 8px;
        letter-spacing: 0.5px;
      }

      .subtitle {
        display: block;
        font-size: 14px;
        color: #8c8c8c;
      }
    }

    .form-area {
      margin-bottom: 24px;

      .input-item {
        margin-bottom: 20px;

        .label {
          display: block;
          font-size: 14px;
          font-weight: 600;
          color: #4a4a4a;
          margin-bottom: 8px;
          padding-left: 4px;
        }

        .input {
          width: 100%;
          height: 48px;
          background-color: #f8f9fa;
          border: 1px solid #edf2f7;
          border-radius: $uni-border-radius-base;
          padding: 0 16px;
          font-size: 15px;
          color: #2d3748;
          box-sizing: border-box;
          transition: all 0.2s ease-in-out;

          &:focus {
            border-color: $uni-color-primary;
            background-color: #ffffff;
          }
        }
      }
    }

    .action-area {
      .error-msg-area {
        margin-bottom: 16px;
        padding: 10px 12px;
        background-color: #fff1f0;
        border: 1px solid #ffa39e;
        border-radius: $uni-border-radius-base;
        animation: shake 0.4s ease-in-out;

        .error-text {
          font-size: 13px;
          color: $uni-color-error;
          display: block;
        }
      }

      @keyframes shake {
        0%, 100% { transform: translateX(0); }
        25% { transform: translateX(-4px); }
        75% { transform: translateX(4px); }
      }

      .submit-btn {
        width: 100%;
        height: 50px;
        line-height: 50px;
        background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
        color: #ffffff;
        font-size: 16px;
        font-weight: 600;
        border-radius: $uni-border-radius-base;
        border: none;
        box-shadow: 0 6px 16px rgba(255, 107, 107, 0.25);
        transition: all 0.2s ease;

        &:active {
          transform: translateY(1px);
          box-shadow: 0 4px 10px rgba(255, 107, 107, 0.2);
        }
      }

      .toggle-mode {
        margin-top: 20px;
        text-align: center;

        .toggle-text {
          font-size: 14px;
          color: $uni-color-primary;
          cursor: pointer;
          font-weight: 500;
          
          &:active {
            opacity: 0.8;
          }
        }
      }
    }
  }
}
</style>
