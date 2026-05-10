<template>
  <view class="home-container">
    <view v-if="loading" class="loading-state">
      <text>{{ $t('index.loadingTitle') }}</text>
    </view>

    <view v-else-if="overviewData" class="content-area">
      <!-- Welcome Header -->
      <view class="welcome-header">
        <view class="welcome-left">
          <text class="greeting">Hi, {{ userStore.username }}</text>
          <text class="sub-greeting">{{ $t('index.welcomeText') }}</text>
        </view>
      </view>

      <!-- Inventory Dashboard -->
      <view class="dashboard-card" @click="goToInventory">
        <view class="dashboard-bg-gradient"></view>
        <view class="dashboard-content">
          <view class="stat-item">
            <text class="num">{{ overviewData.inventory_summary.total_items }}</text>
            <text class="label">{{ $t('index.dashboardAllIngredients') }}</text>
          </view>
          <view class="stat-divider"></view>
          <view class="stat-item">
            <text class="num highlight-warning">{{ overviewData.inventory_summary.low_stock_count }}</text>
            <text class="label">{{ $t('index.dashboardLowStock') }}</text>
          </view>
          <view class="stat-divider"></view>
          <view class="stat-item">
            <text class="num highlight-error">{{ overviewData.inventory_summary.expiring_count }}</text>
            <text class="label">{{ $t('index.dashboardExpiring') }}</text>
          </view>
        </view>
        <view class="dashboard-footer">
          <text>{{ $t('index.dashboardFooter') }}</text>
        </view>
      </view>

      <!-- Quick shortcut: In-stock recipes -->
      <view class="quick-shortcut-card" @click="goToInStockRecipes">
        <view class="shortcut-content">
          <text class="shortcut-icon">🧊</text>
          <view class="shortcut-text">
            <text class="shortcut-title">{{ $t('index.inStockTitle') }}</text>
            <text class="shortcut-desc">{{ $t('index.inStockDesc') }}</text>
          </view>
        </view>
        <text class="shortcut-arrow">→</text>
      </view>

      <!-- Expiring Rescue -->
      <view class="section" v-show="overviewData.expiring_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">{{ $t('index.expiringTitle') }}</text>
          <text class="subtitle">{{ $t('index.expiringSubtitle') }}</text>
        </view>
        <scroll-view id="scroll-expiring" class="horizontal-scroll" scroll-x="true" show-scrollbar="false" :scroll-anchoring="true">
          <view class="scroll-wrapper">
            <RecipeCard 
              v-for="recipe in overviewData.expiring_recommendations" 
              :key="recipe.recipe_id" 
              :recipe="recipe" 
            />
          </view>
        </scroll-view>
      </view>

      <!-- My Private Recipes -->
      <view class="section" v-if="overviewData.private_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">{{ $t('index.privateRecipesTitle') }}</text>
          <text class="subtitle">{{ $t('index.privateRecipesSubtitle') }}</text>
        </view>
        <view class="private-list">
          <view
            class="private-item"
            v-for="pr in overviewData.private_recommendations"
            :key="pr.recipe_id"
            @click="goToRecipeDetail(pr)"
          >
            <view class="private-main">
              <text class="private-name">{{ pr.recipe_name }}</text>
              <view class="private-meta">
                <text class="meta-tag" v-if="pr.cuisine_type">{{ pr.cuisine_type }}</text>
                <text class="meta-tag" v-if="pr.flavor_type">{{ pr.flavor_type }}</text>
                <text class="meta-tag">{{ $t('index.matchRateLabel') }} {{ (pr.match_rate * 100).toFixed(0) }}%</text>
              </view>
            </view>
            <view class="missing-box" v-if="pr.missing_ingredients?.length">
              <text class="missing-title">{{ $t('index.missingIngredientsLabel') }}</text>
              <view class="missing-row">
                <text
                  class="missing-pill"
                  v-for="(m, idx) in pr.missing_ingredients.slice(0, 6)"
                  :key="idx"
                >{{ m.name }} {{ m.quantity }}{{ m.unit }}</text>
                <text class="missing-more" v-if="pr.missing_ingredients.length > 6">{{ $t('index.missingMoreLabel') }} {{ pr.missing_ingredients.length }} {{ $t('index.missingMoreUnit') }}</text>
              </view>
              <view class="private-cart-row">
                <view
                  class="btn-missing-cart"
                  :class="{ loading: addingMissingToCart[privateCartKey(pr)] }"
                  @click.stop="addPrivateMissingToShopping(pr)"
                >
                  <text>{{ addingMissingToCart[privateCartKey(pr)] ? '…' : $t('index.btnAddMissingToCart') }}</text>
                </view>
              </view>
            </view>
            <view class="missing-box" v-else>
              <text class="missing-ok">{{ $t('index.ingredientsPrepared') }}</text>
            </view>
          </view>
        </view>
      </view>

      <!-- Today's Recommendations -->
      <view class="section" v-if="overviewData.today_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">{{ $t('index.todayRecommendTitle') }}</text>
          <text class="more" @click="goToRecipeSearch">{{ $t('index.btnViewMore') }}</text>
        </view>
        <view class="waterfall-grid">
          <!-- Left Column -->
          <view class="waterfall-column">
            <view 
              class="waterfall-item" 
              v-for="recipe in leftColumn" 
              :key="recipe.recipe_id"
              @click="goToRecipeDetail(recipe)"
            >
              <view class="item-img-box" :style="{ height: getItemImageHeight(recipe) }">
                <image class="item-img" :src="getRecipeImage(recipe.recipe_name, recipe.image_url)" mode="aspectFill"></image>
                <view v-if="recipe.source === 'private'" class="private-badge">私人</view>
                <view class="difficulty-badge" :class="getDifficultyClass(recipe.difficulty_level)">
                  {{ recipe.difficulty_level }}
                </view>
              </view>
              <view class="item-info">
                <text class="item-title">{{ recipe.recipe_name }}</text>
                <view class="item-tags">
                  <text class="tag" v-if="recipe.cuisine_type">{{ recipe.cuisine_type }}</text>
                  <text class="tag" v-if="recipe.flavor_type">{{ recipe.flavor_type }}</text>
                </view>
                <view class="item-footer">
                  <text class="time" v-if="recipe.cooking_time > 0">⏱ {{ recipe.cooking_time }}{{ $t('history.minutesUnit') }}</text>
                  <text class="time" v-else>⏱ —</text>
                  <text class="match" v-if="recipe.match_rate !== undefined">
                    {{ (recipe.match_rate * 100).toFixed(0) }}%
                  </text>
                </view>
              </view>
            </view>
          </view>

          <!-- Right Column -->
          <view class="waterfall-column">
            <view 
              class="waterfall-item" 
              v-for="recipe in rightColumn" 
              :key="recipe.recipe_id"
              @click="goToRecipeDetail(recipe)"
            >
              <view class="item-img-box" :style="{ height: getItemImageHeight(recipe) }">
                <image class="item-img" :src="getRecipeImage(recipe.recipe_name, recipe.image_url)" mode="aspectFill"></image>
                <view v-if="recipe.source === 'private'" class="private-badge">私人</view>
                <view class="difficulty-badge" :class="getDifficultyClass(recipe.difficulty_level)">
                  {{ recipe.difficulty_level }}
                </view>
              </view>
              <view class="item-info">
                <text class="item-title">{{ recipe.recipe_name }}</text>
                <view class="item-tags">
                  <text class="tag" v-if="recipe.cuisine_type">{{ recipe.cuisine_type }}</text>
                  <text class="tag" v-if="recipe.flavor_type">{{ recipe.flavor_type }}</text>
                </view>
                <view class="item-footer">
                  <text class="time" v-if="recipe.cooking_time > 0">⏱ {{ recipe.cooking_time }}{{ $t('history.minutesUnit') }}</text>
                  <text class="time" v-else>⏱ —</text>
                  <text class="match" v-if="recipe.match_rate !== undefined">
                    {{ (recipe.match_rate * 100).toFixed(0) }}%
                  </text>
                </view>
              </view>
            </view>
          </view>
        </view>
      </view>

      <!-- Personalized Recommendations -->
      <view class="section" v-show="overviewData.personalized_recommendations?.length > 0">
        <view class="section-header">
          <text class="title">{{ $t('index.guessYourLikeTitle') }}</text>
        </view>
        <scroll-view id="scroll-regular" class="horizontal-scroll" scroll-x="true" show-scrollbar="false" :scroll-anchoring="true">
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

    <!-- Fixed Bottom Tab Bar -->
    <view class="bottom-tab-bar">
      <view class="tab-item active">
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
      <view class="tab-item" @click="goToProfile">
        <text class="icon">👨‍🍳</text>
        <text class="label">{{ $t('common.tab.profile') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';
import { useUserStore } from '../../store/user';
import RecipeCard from '../../components/RecipeCard.vue';
import { getRecipeImage } from '../../utils/recipe-images';

const userStore = useUserStore();
const { t } = useI18n();
const loading = ref(true);
const overviewData = ref({
  inventory_summary: { total_items: 0, expiring_count: 0, low_stock_count: 0 },
  expiring_recommendations: [],
  private_recommendations: [],
  today_recommendations: [],
  personalized_recommendations: []
});
const addingMissingToCart = ref({});

const privateCartKey = (pr) => pr.private_recipe_id || pr.recipe_id;

const leftColumn = computed(() => {
  if (!overviewData.value || !overviewData.value.today_recommendations) return [];
  return overviewData.value.today_recommendations.filter((_, idx) => idx % 2 === 0);
});

const rightColumn = computed(() => {
  if (!overviewData.value || !overviewData.value.today_recommendations) return [];
  return overviewData.value.today_recommendations.filter((_, idx) => idx % 2 === 1);
});

const getItemImageHeight = (recipe) => {
  if (!recipe) return '165px';
  const idStr = String(recipe.recipe_id || recipe.id || recipe.recipe_name || 'default');
  let hash = 0;
  for (let i = 0; i < idStr.length; i++) {
    hash = idStr.charCodeAt(i) + ((hash << 5) - hash);
  }
  const heights = ['140px', '180px', '225px', '165px'];
  return heights[Math.abs(hash) % 4];
};

const fetchOverview = async () => {
  try {
    // If we already have data, don't show full screen loading to avoid flicker
    if (overviewData.value.today_recommendations.length === 0) {
      loading.value = true;
    }
    const res = await http.get('/api/home/overview');
    
    // Use nextTick to ensure UI is ready before updating data that triggers scroll logic
    nextTick(() => {
      overviewData.value = res;
      loading.value = false;
    });
  } catch (err) {
    console.error('Fetch overview failed', err);
    loading.value = false;
  }
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.home') });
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

const goToRecipeSearch = () => {
  uni.navigateTo({ url: '/pages/recipe/search' });
};

const goToInStockRecipes = () => {
  uni.navigateTo({ url: '/pages/recipe/search?only_in_stock=1' });
};

// const defaultImg = ... (Removed in favor of getRecipeImage)

const goToRecipeDetail = (recipe) => {
  const matchRate = recipe.match_rate || 0;
  const id = recipe.recipe_id;
  const url =
    recipe.source === 'private'
      ? `/pages/private-recipe/detail?id=${id}&match_rate=${matchRate}`
      : `/pages/recipe/detail?id=${id}&match_rate=${matchRate}`;
  uni.navigateTo({ url });
};

const addPrivateMissingToShopping = async (pr) => {
  const key = privateCartKey(pr);
  if (!pr.missing_ingredients?.length || addingMissingToCart.value[key]) return;
  addingMissingToCart.value = { ...addingMissingToCart.value, [key]: true };
  try {
    const data = await http.post('/api/shopping-list/bulk', {
      merge_existing: true,
      items: pr.missing_ingredients.map((m) => ({
        name: m.name,
        quantity: m.quantity,
        unit: m.unit
      }))
    });
    const c = data?.created_count ?? 0;
    const m = data?.merged_count ?? 0;
    uni.showToast({ title: t('index.toastAddedToCart', { created: c, merged: m }), icon: 'success' });
  } catch (e) {
    console.error(e);
  } finally {
    addingMissingToCart.value = { ...addingMissingToCart.value, [key]: false };
  }
};

const getDifficultyClass = (level) => {
  switch (level) {
    case '简单': return 'badge-easy';
    case '中等': return 'badge-medium';
    case '困难': return 'badge-hard';
    default: return 'badge-easy';
  }
};
</script>

<style lang="scss" scoped>
.home-container {
  min-height: 100vh;
  background-color: $uni-bg-color-grey;
  padding-bottom: 100px;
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
  padding: 30px 12px 20px;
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
  margin: 16px 6px;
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

.quick-shortcut-card {
  margin: 12px 6px;
  padding: 16px 16px;
  background: linear-gradient(135deg, #4a90e2 0%, #357abd 100%);
  border-radius: 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 6px 16px rgba(74, 144, 226, 0.25);
  transition: transform 0.2s ease-in-out;

  &:active {
    transform: scale(0.98);
  }

  .shortcut-content {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: 1;

    .shortcut-icon {
      font-size: 28px;
    }

    .shortcut-text {
      display: flex;
      flex-direction: column;
      gap: 2px;

      .shortcut-title {
        font-size: 15px;
        font-weight: bold;
        color: #fff;
      }

      .shortcut-desc {
        font-size: 12px;
        color: rgba(255, 255, 255, 0.9);
      }
    }
  }

  .shortcut-arrow {
    font-size: 18px;
    color: #fff;
    font-weight: bold;
  }
}

.section {
  margin-top: 24px;
  
  .section-header {
    padding: 0 12px;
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

  .private-list {
    padding: 0 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .private-item {
    background: #fff;
    border-radius: 14px;
    border: 1px solid #f0f2f5;
    box-shadow: 0 4px 12px rgba(0,0,0,0.04);
    padding: 14px 14px 12px;
  }

  .private-main {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .private-name {
    font-size: 16px;
    font-weight: 800;
    color: #2d3748;
  }

  .private-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .meta-tag {
    font-size: 10px;
    color: $uni-color-primary;
    background-color: #fff1f0;
    padding: 2px 8px;
    border-radius: 12px;
  }

  .missing-box {
    margin-top: 10px;
    background: #fafbfc;
    border: 1px dashed #e2e8f0;
    border-radius: 12px;
    padding: 10px 12px;
  }

  .missing-title {
    font-size: 11px;
    color: #718096;
  }

  .missing-row {
    margin-top: 6px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .missing-pill {
    font-size: 10px;
    color: #cf1322;
    background: #fff1f0;
    border: 1px solid #ffa39e;
    padding: 2px 8px;
    border-radius: 999px;
  }

  .missing-more {
    font-size: 10px;
    color: #718096;
    padding: 2px 4px;
  }

  .missing-ok {
    font-size: 11px;
    color: $uni-color-success;
    font-weight: 700;
  }

  .private-cart-row {
    margin-top: 12px;
    display: flex;
    justify-content: flex-end;
  }

  .btn-missing-cart {
    padding: 8px 16px;
    border-radius: 999px;
    background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
    box-shadow: 0 2px 8px rgba(255, 107, 107, 0.35);

    text {
      font-size: 12px;
      color: #fff;
      font-weight: bold;
    }

    &:active {
      transform: scale(0.97);
    }

    &.loading {
      background: #e2e8f0;
      box-shadow: none;
      text {
        color: #718096;
      }
    }
  }

  .horizontal-scroll {
    width: 100%;
    
    .scroll-wrapper {
      display: flex;
      padding: 4px 6px 12px;
      /* Optional: Use a pseudo element for right padding */
      &::after {
        content: '';
        padding-right: 4px;
      }
    }
  }

  .waterfall-grid {
    display: flex;
    justify-content: space-between;
    padding: 4px 6px 12px;

    .waterfall-column {
      width: calc(50% - 3px);
      display: flex;
      flex-direction: column;
    }

    .waterfall-item {
      width: 100%;
      margin-bottom: 6px;
      background-color: #ffffff;
      border-radius: 10px;
      overflow: hidden;
      box-shadow: 0 4px 12px rgba(0,0,0,0.04);
      display: flex;
      flex-direction: column;
      border: 1px solid #f0f2f5;
      transition: transform 0.2s ease-in-out;

      &:active {
        transform: scale(0.98);
      }

      .item-img-box {
        position: relative;
        width: 100%;

        .item-img {
          width: 100%;
          height: 100%;
        }

        .private-badge {
          position: absolute;
          top: 8px;
          left: 8px;
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 10px;
          color: #fff;
          font-weight: bold;
          background: rgba(0, 0, 0, 0.55);
          z-index: 2;
        }

        .difficulty-badge {
          position: absolute;
          top: 8px;
          right: 8px;
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 10px;
          color: #fff;
          font-weight: bold;
          z-index: 2;
        }

        .badge-easy { background-color: $uni-color-success; }
        .badge-medium { background-color: $uni-color-warning; }
        .badge-hard { background-color: $uni-color-error; }
      }

      .item-info {
        padding: 12px;
        display: flex;
        flex-direction: column;
        flex: 1;

        .item-title {
          font-size: 14px;
          font-weight: bold;
          color: #2d3748;
          margin-bottom: 6px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }

        .item-tags {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
          margin-bottom: 8px;

          .tag {
            font-size: 10px;
            color: $uni-color-primary;
            background-color: #fff1f0;
            padding: 1px 6px;
            border-radius: 4px;
          }
        }

        .item-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-top: auto;

          .time {
            font-size: 11px;
            color: $uni-text-color-grey;
          }

          .match {
            font-size: 11px;
            color: #ff4d4f;
            font-weight: bold;
          }
        }
      }
    }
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
