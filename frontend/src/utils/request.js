import Request from 'luch-request';
import { useUserStore } from '../store/user';
import i18n from '../i18n/index';

const http = new Request({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 120000,  // 120s timeout for LLM API calls (Deep Seek can be slow)
  header: {
    'Content-Type': 'application/json'
  }
});

// Helper to get i18n translation
const getTranslation = (key, defaultText) => {
  try {
    return i18n.global.t(key) || defaultText;
  } catch (e) {
    return defaultText;
  }
};

// Request Interceptor
http.interceptors.request.use((config) => {
  const userStore = useUserStore();
  if (userStore.token) {
    config.header['Authorization'] = `Bearer ${userStore.token}`;
  }
  return config;
}, config => {
  return Promise.reject(config);
});

// Response Interceptor
http.interceptors.response.use((response) => {
  const res = response.data;
  // If the custom code is not 0, it is judged as an error.
  if (res.code !== 0) {
    // 4010: Unauthorized or token expired
    if (res.code === 4010) {
      // Get current page to avoid redundant toast/redirect on login page
      const pages = getCurrentPages();
      const currentPage = pages[pages.length - 1]?.route || '';
      const isLoginPage = currentPage.includes('login/login');

      if (!isLoginPage) {
        uni.showToast({
          title: res.message || getTranslation('request.tokenExpired', '登录过期，请重新登录'),
          icon: 'none'
        });
        const userStore = useUserStore();
        userStore.clearToken();
        // Redirect to login page
        uni.reLaunch({ url: '/pages/login/login' });
      }
    }

    // Reject to allow pages to handle business errors (e.g., login failed) inline
    return Promise.reject(new Error(res.message || 'Error'));
  } else {
    return res.data; // Return only the expected data payload
  }
}, (error) => {
  let message = getTranslation('request.networkError', '网络或服务器错误');
  if (error && error.statusCode) {
    switch (error.statusCode) {
      case 401:
        message = getTranslation('request.authFailed', '认证失败，请重新登录');
        const userStore = useUserStore();
        userStore.clearToken();
        uni.reLaunch({ url: '/pages/login/login' });
        break;
      case 404:
        message = getTranslation('request.notFound', '请求地址不存在');
        break;
      case 500:
        message = getTranslation('request.serverError', '服务器内部错误');
        break;
      default:
        message = `异常: ${error.statusCode}`;
    }
  }
  uni.showToast({
    title: message,
    icon: 'none',
    duration: 2000
  });
  return Promise.reject(error);
});

export default http;
