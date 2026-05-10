import { defineStore } from 'pinia';

export const useUserStore = defineStore('user', {
  state: () => ({
    userId: null,
    username: '',
    token: '',
    profile: null,
    language: 'zh'
  }),
  actions: {
    setLoginData(data) {
      this.userId = data.user_id;
      this.username = data.username;
      this.token = data.access_token;
    },
    setProfile(profileData) {
      this.profile = profileData;
    },
    setLanguage(lang) {
      this.language = lang;
    },
    clearToken() {
      this.userId = null;
      this.username = '';
      this.token = '';
      this.profile = null;
    },
    logout() {
      this.clearToken();
    }
  },
  // Use pinia-plugin-persistedstate to save in local storage automatically
  persist: {
    key: 'recipe_user_store',
    paths: ['userId', 'username', 'token', 'profile', 'language']
  }
});
