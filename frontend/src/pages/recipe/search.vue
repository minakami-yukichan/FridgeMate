<template>
  <view class="search-container">
    <!-- Header search bar or title -->
    <view class="header-section" v-if="!onlyInStock">
      <view class="search-bar">
        <input
          class="search-input"
          type="text"
          v-model="keyword"
          :placeholder="$t('recipe.search.placeholderSearch')"
          @confirm="onSearch"
        />
        <text class="search-icon">🔍</text>
      </view>
    </view>

    <view class="header-section" v-else>
      <text class="in-stock-title">{{ $t('recipe.search.inStockTitle') }}</text>
      <text class="in-stock-subtitle">{{ $t('recipe.search.inStockSubtitle') }}</text>
    </view>

    <!-- Content result area -->
    <scroll-view class="result-scroll" scroll-y="true" @scrolltolower="loadMore">
      <view class="result-wrapper">
        <view class="empty-state" v-if="!loading && recipeList.length === 0">
          <text>{{ $t('recipe.search.emptyState') }}</text>
        </view>

        <!-- Use a flexible grid layout for recipe cards in search results -->
        <view class="grid-layout">
          <view class="grid-item" v-for="recipe in recipeList" :key="recipe.recipe_id" @click="goToDetail(recipe.recipe_id)">
            <image 
              class="item-img" 
              :src="getRecipeImage(recipe.recipe_name, recipe.image_url)" 
              mode="aspectFill"
            ></image>
            <view class="item-content">
              <text class="item-title">{{ recipe.recipe_name }}</text>
              <view class="meta">
                <text class="time">⏱ {{ recipe.cooking_time }}{{ $t('recipe.search.minUnit') }}</text>
                <text class="cuisine">{{ recipe.cuisine_type }}</text>
              </view>
            </view>
          </view>
        </view>

        <view class="loading-more" v-if="loading">
          <text>{{ $t('common.loading') }}</text>
        </view>
        <view class="no-more" v-if="!loading && !hasMore && recipeList.length > 0">
          <text>{{ $t('common.noMore') }}</text>
        </view>
      </view>
    </scroll-view>

  </view>
</template>

<script setup>
import { ref, computed } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';
import { getRecipeImage } from '../../utils/recipe-images';

const { t } = useI18n();

const recipeList = ref([]);
const keyword = ref('');
const page = ref(1);
const pageSize = ref(20);
const hasMore = ref(true);
const loading = ref(false);
const onlyInStock = ref(false);

// const defaultImg = ... (Removed)

const pageTitle = computed(() => {
  return onlyInStock.value ? t('recipe.search.inStockTitle') : t('nav.recipeSearch');
});

onLoad((options) => {
  if (options.keyword) {
    keyword.value = options.keyword;
  }
  if (options.only_in_stock === '1' || options.only_in_stock === 1) {
    onlyInStock.value = true;
  }
  fetchSearch(true);
});

const fetchSearch = async (reset = false) => {
  if (loading.value) return;
  if (reset) {
    page.value = 1;
    recipeList.value = [];
    hasMore.value = true;
  }

  if (!hasMore.value) return;

  try {
    loading.value = true;

    if (onlyInStock.value) {
      const payload = {
        only_in_stock: true,
        page: page.value,
        page_size: pageSize.value
      };
      const res = await http.post('/api/recommend/by-inventory', payload);
      recipeList.value = [...recipeList.value, ...(res.recommendations || [])];
      hasMore.value = res.has_more || false;
      page.value += 1;
    } else {
      const params = {
        page: page.value,
        page_size: pageSize.value
      };
      if (keyword.value) params.keyword = keyword.value;
      const res = await http.get('/api/recipe/search', { params });
      recipeList.value = [...recipeList.value, ...res.list];
      hasMore.value = res.has_more;
      page.value += 1;
    }
  } catch (err) {
    console.error('Fetch recipes failed', err);
  } finally {
    loading.value = false;
  }
};

const onSearch = () => {
  fetchSearch(true);
};

const loadMore = () => {
  fetchSearch(false);
};

const goToDetail = (id) => {
  uni.navigateTo({ url: `/pages/recipe/detail?id=${id}` });
};

onShow(() => {
  uni.setNavigationBarTitle({ title: pageTitle.value });
});
</script>

<style lang="scss" scoped>
.search-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: $uni-bg-color-grey;
}

.header-section {
  padding: 16px 20px;
  background-color: #fff;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  flex-direction: column;

  .search-bar {
    position: relative;
    background-color: #f5f6f8;
    border-radius: 20px;
    height: 40px;
    display: flex;
    align-items: center;
    padding: 0 16px;

    .search-icon {
      font-size: 16px;
      margin-right: 8px;
    }

    .search-input {
      flex: 1;
      height: 100%;
      font-size: 14px;
    }
  }

  .in-stock-title {
    font-size: 18px;
    font-weight: bold;
    color: #2d3748;
    margin-bottom: 4px;
  }

  .in-stock-subtitle {
    font-size: 12px;
    color: $uni-text-color-grey;
  }
}

.result-scroll {
  flex: 1;
  overflow: hidden;

  .result-wrapper {
    padding: 16px 20px;

    .empty-state {
      text-align: center;
      padding: 60px 0;
      color: $uni-text-color-grey;
      font-size: 14px;
    }

    .grid-layout {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;

      .grid-item {
        width: calc(50% - 8px);
        background-color: #fff;
        border-radius: $uni-border-radius-lg;
        overflow: hidden;
        box-shadow: 0 4px 12px rgba(0,0,0,0.03);
        display: flex;
        flex-direction: column;
        transition: transform 0.2s ease-in-out;

        &:active {
          transform: translateY(1px);
        }

        .item-img {
          width: 100%;
          height: 130px;
        }

        .item-content {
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

          .meta {
            display: flex;
            justify-content: space-between;
            align-items: center;

            .time {
              font-size: 11px;
              color: $uni-text-color-grey;
            }

            .cuisine {
              font-size: 11px;
              color: $uni-color-primary;
              background-color: #fff1f0;
              padding: 1px 6px;
              border-radius: 4px;
            }
          }
        }
      }
    }

    .loading-more, .no-more {
      text-align: center;
      padding: 24px 0;
      font-size: 12px;
      color: $uni-text-color-grey;
    }
  }
}
</style>
