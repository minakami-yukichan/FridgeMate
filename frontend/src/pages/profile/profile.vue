<template>
  <view class="profile-container">
    <view v-if="loading" class="loading-state">
      <text>{{ $t('profile.loadingTitle') }}</text>
    </view>

    <view v-else class="content-wrapper">
      <!-- Top banner / account summary -->
      <view class="profile-card">
        <view class="avatar">👨‍🍳</view>
        <text class="username">{{ profile.username }}</text>
        <text class="email" v-if="profile.email">{{ profile.email }}</text>
      </view>

      <!-- Language selection card -->
      <view class="lang-card">
        <view class="section-title">{{ $t('profile.langTitle') }}</view>
        <view class="lang-options">
          <view :class="['lang-btn', userStore.language === 'zh' ? 'active' : '']" @click="switchLang('zh')">
            {{ $t('profile.langZh') }}
          </view>
          <view :class="['lang-btn', userStore.language === 'en' ? 'active' : '']" @click="switchLang('en')">
            {{ $t('profile.langEn') }}
          </view>
        </view>
      </view>

      <!-- Preferences and goals configuration form -->
      <view class="form-card">
        <view class="section-title">{{ $t('profile.sectionPreferences') }}</view>

        <view class="form-item">
          <text class="label">{{ $t('profile.labelCuisines') }}</text>
          <input
            class="input"
            type="text"
            v-model="cuisinesInput"
            :placeholder="$t('profile.placeholderCuisines')"
          />
        </view>

        <view class="form-item">
          <text class="label">{{ $t('profile.labelFlavors') }}</text>
          <input
            class="input"
            type="text"
            v-model="flavorsInput"
            :placeholder="$t('profile.placeholderFlavors')"
          />
        </view>

        <view class="form-item">
          <text class="label">{{ $t('profile.labelDietGoal') }}</text>
          <input
            class="input"
            type="text"
            v-model="profile.diet_goal"
            :placeholder="$t('profile.placeholderDietGoal')"
          />
        </view>

        <view class="form-item">
          <text class="label">{{ $t('profile.labelAllergies') }}</text>
          <input
            class="input"
            type="text"
            v-model="allergiesInput"
            :placeholder="$t('profile.placeholderAllergies')"
          />
        </view>

        <view class="form-item">
          <text class="label">{{ $t('profile.labelDisliked') }}</text>
          <input
            class="input"
            type="text"
            v-model="dislikedInput"
            :placeholder="$t('profile.placeholderDisliked')"
          />
        </view>

        <button class="save-btn" :loading="saving" @click="handleSave">
          {{ $t('profile.btnSave') }}
        </button>
      </view>

      <view class="menu-card">
        <view class="menu-item" @click="goToPrivateRecipes">
          <text class="menu-title">{{ $t('profile.menuMyRecipes') }}</text>
          <text class="menu-arrow">›</text>
        </view>
      </view>

      <!-- Logout action -->
      <button class="logout-btn" @click="handleLogout">
        {{ $t('profile.btnLogout') }}
      </button>
    </view>

    <!-- Fixed Bottom Tab Bar -->
    <view class="bottom-tab-bar">
      <view class="tab-item" @click="goToHome">
        <text class="icon">🏠</text>
        <text class="label">{{ $t('common.tab.home') }}</text>
      </view>
      <view class="tab-item" @click="goToHistory">
        <text class="icon">🕒</text>
        <text class="label">{{ $t('common.tab.history') }}</text>
      </view>
      <view class="tab-item tab-item-assistant" @click="goToDialogue">
        <text class="icon">🤖</text>
        <text class="label">{{ $t('common.tab.assistant') }}</text>
      </view>
      <view class="tab-item" @click="goToShopping">
        <text class="icon">🛒</text>
        <text class="label">{{ $t('common.tab.shopping') }}</text>
      </view>
      <view class="tab-item active">
        <text class="icon">👨‍🍳</text>
        <text class="label">{{ $t('common.tab.profile') }}</text>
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
import i18n from '../../i18n/index';

const userStore = useUserStore();
const { t } = useI18n();
const loading = ref(true);
const saving = ref(false);

const profile = reactive({
  username: '',
  email: '',
  diet_goal: ''
});

const cuisinesInput = ref('');
const flavorsInput = ref('');
const allergiesInput = ref('');
const dislikedInput = ref('');

const fetchProfile = async () => {
  try {
    loading.value = true;
    const res = await http.get('/api/user/profile');
    profile.username = res.username;
    profile.email = res.email;
    profile.diet_goal = res.diet_goal || '无';

    cuisinesInput.value = (res.preferred_cuisines || []).join(', ');
    flavorsInput.value = (res.preferred_flavors || []).join(', ');
    allergiesInput.value = (res.food_allergies || []).join(', ');
    dislikedInput.value = (res.disliked_ingredients || []).join(', ');
  } catch (err) {
    console.error('Fetch profile failed', err);
  } finally {
    loading.value = false;
  }
};

const handleSave = async () => {
  const payload = {
    preferred_cuisines: cuisinesInput.value.split(',').map(s => s.trim()).filter(Boolean),
    preferred_flavors: flavorsInput.value.split(',').map(s => s.trim()).filter(Boolean),
    diet_goal: profile.diet_goal || '无',
    food_allergies: allergiesInput.value.split(',').map(s => s.trim()).filter(Boolean),
    disliked_ingredients: dislikedInput.value.split(',').map(s => s.trim()).filter(Boolean)
  };

  try {
    saving.value = true;
    await http.put('/api/user/profile', payload);
    uni.showToast({ title: t('profile.toastSaved'), icon: 'success' });
    fetchProfile();
  } catch (err) {
    console.error('Save profile failed', err);
  } finally {
    saving.value = false;
  }
};

const handleLogout = () => {
  uni.showModal({
    title: t('profile.modalLogoutTitle'),
    content: t('profile.modalLogoutContent'),
    success: (res) => {
      if (res.confirm) {
        userStore.logout();
        uni.reLaunch({ url: '/pages/login/login' });
      }
    }
  });
};

const switchLang = (lang) => {
  console.log('[Profile] Switching language to:', lang);
  console.log('[Profile] Before: i18n.global.locale.value =', i18n.global.locale.value);
  userStore.setLanguage(lang);
  i18n.global.locale.value = lang;
  console.log('[Profile] After: i18n.global.locale.value =', i18n.global.locale.value);
  uni.showToast({ title: t('profile.toastLangChanged'), icon: 'success' });
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.profile') });
  fetchProfile();
});

const goToHome = () => {
  uni.navigateTo({ url: '/pages/index/index' });
};

const goToHistory = () => {
  uni.navigateTo({ url: '/pages/history/index' });
};

const goToDialogue = () => {
  uni.navigateTo({ url: '/pages/dialogue/index' });
};

const goToShopping = () => {
  uni.navigateTo({ url: '/pages/shopping/index' });
};

const goToPrivateRecipes = () => {
  uni.navigateTo({ url: '/pages/private-recipe/list' });
};
</script>

<style lang="scss" scoped>
.profile-container {
  min-height: 100vh;
  background-color: #f7fafc;
  padding: 24px 20px 100px;
}

.loading-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 80vh;
  color: #718096;
  font-size: 14px;
}

.profile-card {
  background-color: #ffffff;
  border-radius: 16px;
  padding: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: 0 4px 12px rgba(0,0,0,0.02);
  margin-bottom: 24px;
  border: 1px solid #edf2f7;

  .avatar {
    font-size: 40px;
    background-color: #fff1f0;
    width: 72px;
    height: 72px;
    border-radius: 36px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 12px;
    box-shadow: 0 4px 12px rgba(255, 107, 107, 0.1);
  }

  .username {
    font-size: 18px;
    font-weight: bold;
    color: #2d3748;
    margin-bottom: 4px;
  }

  .email {
    font-size: 12px;
    color: #a0aec0;
  }
}

.lang-card {
  background-color: #ffffff;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.02);
  margin-bottom: 24px;
  border: 1px solid #edf2f7;

  .section-title {
    font-size: 16px;
    font-weight: bold;
    color: #2d3748;
    margin-bottom: 16px;
    border-left: 4px solid #ff6b6b;
    padding-left: 8px;
    line-height: 1;
  }

  .lang-options {
    display: flex;
    gap: 12px;

    .lang-btn {
      flex: 1;
      padding: 12px 16px;
      border-radius: 8px;
      text-align: center;
      font-size: 14px;
      font-weight: 600;
      border: 1px solid #edf2f7;
      background-color: #f7fafc;
      color: #4a5568;
      transition: all 0.2s ease;

      &.active {
        background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
        color: #ffffff;
        border-color: #ff6b6b;
      }

      &:active {
        transform: scale(0.98);
      }
    }
  }
}

.form-card {
  background-color: #ffffff;
  border-radius: 16px;
  padding: 24px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.02);
  margin-bottom: 24px;
  border: 1px solid #edf2f7;

  .section-title {
    font-size: 16px;
    font-weight: bold;
    color: #2d3748;
    margin-bottom: 20px;
    border-left: 4px solid #ff6b6b;
    padding-left: 8px;
    line-height: 1;
  }

  .form-item {
    margin-bottom: 18px;

    .label {
      font-size: 13px;
      font-weight: bold;
      color: #4a5568;
      margin-bottom: 6px;
      display: block;
    }

    .input {
      width: 100%;
      background-color: #f7fafc;
      border: 1px solid #edf2f7;
      border-radius: 8px;
      height: 44px;
      padding: 0 14px;
      font-size: 14px;
      color: #333;
      box-sizing: border-box;
    }
  }

  .save-btn {
    margin-top: 24px;
    width: 100%;
    height: 46px;
    line-height: 46px;
    background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
    color: #ffffff;
    font-size: 15px;
    font-weight: bold;
    border-radius: 23px;
    border: none;
    box-shadow: 0 4px 12px rgba(255, 107, 107, 0.3);

    &:active {
      transform: scale(0.98);
    }
  }
}

.menu-card {
  background-color: #ffffff;
  border-radius: 16px;
  margin-bottom: 24px;
  border: 1px solid #edf2f7;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.02);
  overflow: hidden;
}

.menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 20px;
}

.menu-title {
  font-size: 15px;
  font-weight: 600;
  color: #2d3748;
}

.menu-arrow {
  font-size: 22px;
  color: #cbd5e0;
}

.logout-btn {
  width: 100%;
  height: 46px;
  line-height: 46px;
  background-color: #ffffff;
  color: #e53e3e;
  font-size: 15px;
  font-weight: bold;
  border-radius: 23px;
  border: 1px solid #fed7d7;
  box-shadow: 0 4px 12px rgba(0,0,0,0.02);

  &:active {
    background-color: #fff5f5;
  }
}

.bottom-tab-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 64px;
  background-color: #ffffff;
  display: flex;
  justify-content: space-around;
  align-items: center;
  box-shadow: 0 -4px 15px rgba(0, 0, 0, 0.05);
  border-top: 1px solid #f0f2f5;
  z-index: 100;
  padding-bottom: env(safe-area-inset-bottom);

  .tab-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex: 1;
    height: 100%;
    cursor: pointer;

    .icon {
      font-size: 20px;
      margin-bottom: 3px;
    }

    .label {
      font-size: 11px;
      color: #718096;
    }

    &.active {
      .label {
        color: $uni-color-primary;
        font-weight: bold;
      }
    }

    &.tab-item-assistant {
      position: relative;
      top: -12px;
      width: 58px;
      height: 58px;
      background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
      border-radius: 50%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 12px rgba(255, 107, 107, 0.4);
      border: 3px solid #ffffff;
      z-index: 101;
      flex: none;
      transition: transform 0.2s;

      &:active {
        transform: scale(0.92);
      }

      .icon {
        font-size: 24px;
        margin-bottom: 0;
        color: #fff;
      }

      .label {
        font-size: 10px;
        color: #ffffff;
        font-weight: bold;
      }
    }
  }
}
</style>
