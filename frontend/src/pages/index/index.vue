<template>
  <view class="home-container">
    <view v-if="loading" class="loading-state">
      <text>正在加载为您准备的美味...</text>
    </view>
    
    <view v-else-if="overviewData" class="content-area">
      <!-- Welcome Header -->
      <view class="welcome-header">
        <view class="welcome-left">
          <text class="greeting">Hi, {{ userStore.username }}</text>
          <text class="sub-greeting">今天想吃点什么呢？</text>
        </view>
        <view class="welcome-right">
          <text class="action-top-btn" @click="goToHistory">🕒 历史</text>
          <text class="action-top-btn" @click="goToDialogue">🤖 助手</text>
          <text class="action-top-btn" @click="goToShopping">🛒 清单</text>
          <text class="action-top-btn" @click="goToProfile">👨‍🍳 个人</text>
        </view>
      </view>

      <!-- Inventory Dashboard -->
      <view class="dashboard-card" @click="goToInventory">
        <view class="dashboard-bg-gradient"></view>
        <view class="dashboard-content">
          <view class="stat-item">
            <text class="num">{{ overviewData.inventory_summary.total_items }}</text>
            <text class="label">全部食材</text>
          </view>
          <view class="stat-divider"></view>
          <view class="stat-item">
            <text class="num highlight-warning">{{ overviewData.inventory_summary.low_stock_count }}</text>
            <text class="label">库存紧张</text>
          </view>
          <view class="stat-divider"></view>
          <view class="stat-item">
            <text class="num highlight-error">{{ overviewData.inventory_summary.expiring_count }}</text>
            <text class="label">快过期</text>
          </view>
        </view>
        <view class="dashboard-footer">
          <text>管理我的冰箱 →</text>
        </view>
      </view>

      <!-- Today's Recommendations -->
      <view class="section" v-if="overviewData.today_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">今日推荐</text>
          <text class="more">查看更多</text>
        </view>
        <scroll-view class="horizontal-scroll" scroll-x="true" show-scrollbar="false">
          <view class="scroll-wrapper">
            <RecipeCard 
              v-for="recipe in overviewData.today_recommendations" 
              :key="recipe.recipe_id" 
              :recipe="recipe" 
            />
          </view>
        </scroll-view>
      </view>

      <!-- Expiring Rescue -->
      <view class="section" v-if="overviewData.expiring_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">临期拯救计划</text>
          <text class="subtitle">这些食材快过期啦</text>
        </view>
        <scroll-view class="horizontal-scroll" scroll-x="true" show-scrollbar="false">
          <view class="scroll-wrapper">
            <RecipeCard 
              v-for="recipe in overviewData.expiring_recommendations" 
              :key="recipe.recipe_id" 
              :recipe="recipe" 
            />
          </view>
        </scroll-view>
      </view>

      <!-- Personalized Recommendations -->
      <view class="section" v-if="overviewData.personalized_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">猜你喜欢</text>
        </view>
        <scroll-view class="horizontal-scroll" scroll-x="true" show-scrollbar="false">
          <view class="scroll-wrapper">
            <RecipeCard 
              v-for="recipe in overviewData.personalized_recommendations" 
              :key="recipe.recipe_id" 
              :recipe="recipe" 
            />
          </view>
        </scroll-view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import http from '../../utils/request';
import { useUserStore } from '../../store/user';
import RecipeCard from '../../components/RecipeCard.vue';

const userStore = useUserStore();
const loading = ref(true);
const overviewData = ref(null);

const fetchOverview = async () => {
  try {
    loading.value = true;
    const res = await http.get('/api/home/overview');
    overviewData.value = res;
  } catch (err) {
    console.error('Failed to load home overview:', err);
  } finally {
    loading.value = false;
  }
};

onShow(() => {
  // Check if token exists, otherwise redirect to login
  if (!userStore.token) {
    uni.reLaunch({ url: '/pages/login/login' });
    return;
  }
  fetchOverview();
});

const goToInventory = () => {
  uni.navigateTo({ url: '/pages/inventory/list' });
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

const goToProfile = () => {
  uni.navigateTo({ url: '/pages/profile/profile' });
};
</script>

<style lang="scss" scoped>
.home-container {
  min-height: 100vh;
  background-color: $uni-bg-color-grey;
  padding-bottom: 40px;
}

.loading-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 80vh;
  color: $uni-text-color-grey;
  font-size: 14px;
}

.welcome-header {
  padding: 30px 20px 20px;
  background-color: #fff;
  border-bottom-left-radius: 20px;
  border-bottom-right-radius: 20px;
  box-shadow: 0 4px 10px rgba(0,0,0,0.02);
  display: flex;
  justify-content: space-between;
  align-items: center;

  .welcome-left {
    display: flex;
    flex-direction: column;

    .greeting {
      display: block;
      font-size: 24px;
      font-weight: bold;
      color: $uni-text-color;
      margin-bottom: 4px;
    }

    .sub-greeting {
      font-size: 14px;
      color: $uni-text-color-grey;
    }
  }

  .welcome-right {
    display: flex;
    gap: 6px;

    .action-top-btn {
      font-size: 11px;
      color: $uni-color-primary;
      background-color: #fff1f0;
      border: 1px solid #ffccd5;
      padding: 4px 8px;
      border-radius: 12px;
      font-weight: bold;
      cursor: pointer;

      &:active {
        background-color: #ffeef1;
      }
    }
  }
}

.dashboard-card {
  margin: 20px;
  position: relative;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 8px 20px rgba(255, 107, 107, 0.15);
  overflow: hidden;

  .dashboard-bg-gradient {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #ff6b6b 0%, #ff8787 100%);
  }

  .dashboard-content {
    display: flex;
    justify-content: space-around;
    align-items: center;
    padding: 24px 16px;

    .stat-item {
      display: flex;
      flex-direction: column;
      align-items: center;

      .num {
        font-size: 26px;
        font-weight: 800;
        color: #333;
        margin-bottom: 4px;
      }
      .highlight-warning { color: $uni-color-warning; }
      .highlight-error { color: $uni-color-error; }

      .label {
        font-size: 12px;
        color: #666;
      }
    }

    .stat-divider {
      width: 1px;
      height: 40px;
      background-color: #f0f0f0;
    }
  }

  .dashboard-footer {
    background-color: #fff9f9;
    text-align: center;
    padding: 10px 0;
    font-size: 12px;
    color: $uni-color-primary;
    font-weight: bold;
  }
}

.section {
  margin-top: 24px;
  
  .section-header {
    padding: 0 20px;
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;

    .title {
      font-size: 18px;
      font-weight: bold;
      color: #333;
    }

    .subtitle {
      font-size: 12px;
      color: $uni-color-error;
      margin-left: 8px;
    }

    .more {
      font-size: 12px;
      color: $uni-text-color-grey;
    }
  }

  .horizontal-scroll {
    width: 100%;
    
    .scroll-wrapper {
      display: flex;
      padding: 10px 20px 20px;
      /* Optional: Use a pseudo element for right padding */
      &::after {
        content: '';
        padding-right: 4px;
      }
    }
  }
}
</style>
