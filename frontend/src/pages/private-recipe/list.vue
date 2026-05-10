<template>
  <view class="page">
    <view class="header">
      <input
        class="search"
        type="text"
        v-model="keyword"
        :placeholder="$t('privateRecipe.list.placeholderSearch')"
        @confirm="reload"
      />
    </view>

    <scroll-view class="scroll" scroll-y @scrolltolower="loadMore">
      <view v-if="!loading && items.length === 0" class="empty">
        <text>{{ $t('privateRecipe.list.emptyState') }}</text>
      </view>

      <view
        class="card"
        v-for="it in items"
        :key="it.private_recipe_id"
        @click="openDetail(it.private_recipe_id)"
      >
        <text class="title">{{ it.recipe_name }}</text>
        <view class="meta">
          <text v-if="it.cuisine_type" class="tag">{{ it.cuisine_type }}</text>
          <text v-if="it.flavor_type" class="tag">{{ it.flavor_type }}</text>
          <text v-if="it.cooking_time" class="tag">⏱ {{ it.cooking_time }}{{ $t('privateRecipe.list.minUnit') }}</text>
          <text v-if="it.difficulty_level" class="tag">{{ it.difficulty_level }}</text>
        </view>
      </view>

      <view class="footer" v-if="loading"><text>{{ $t('common.loading') }}</text></view>
      <view class="footer" v-else-if="!hasMore && items.length"><text>{{ $t('common.noMore') }}</text></view>
    </scroll-view>

    <view class="fab" @click="goAdd"><text class="plus">+</text></view>
  </view>
</template>

<script setup>
import { ref } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';

const { t } = useI18n();

const items = ref([]);
const keyword = ref('');
const page = ref(1);
const pageSize = ref(20);
const hasMore = ref(true);
const loading = ref(false);

const fetchPage = async (reset = false) => {
  if (loading.value) return;
  if (reset) {
    page.value = 1;
    items.value = [];
    hasMore.value = true;
  }
  if (!hasMore.value) return;

  loading.value = true;
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value
    };
    if (keyword.value.trim()) params.keyword = keyword.value.trim();
    const res = await http.get('/api/private-recipe', { params });
    items.value = [...items.value, ...res.list];
    hasMore.value = res.has_more;
    page.value += 1;
  } catch (e) {
    console.error(e);
  } finally {
    loading.value = false;
  }
};

const reload = () => fetchPage(true);
const loadMore = () => fetchPage(false);

const openDetail = (id) => {
  uni.navigateTo({ url: `/pages/private-recipe/detail?id=${id}` });
};

const goAdd = () => {
  uni.navigateTo({ url: '/pages/private-recipe/add' });
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.privateRecipeList') });
  reload();
});
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background: #f5f6f8;
  padding-bottom: 24px;
}

.header {
  padding: 16px 20px;
  background: #fff;
  border-bottom: 1px solid #edf2f7;
}

.search {
  width: 100%;
  height: 40px;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  border-radius: 20px;
  padding: 0 16px;
  font-size: 14px;
  box-sizing: border-box;
}

.scroll {
  height: calc(100vh - 72px);
  padding: 16px 20px 80px;
  box-sizing: border-box;
}

.empty {
  text-align: center;
  padding: 48px 0;
  color: #a0aec0;
  font-size: 14px;
}

.card {
  background: #fff;
  border-radius: 14px;
  padding: 16px;
  margin-bottom: 12px;
  border: 1px solid #edf2f7;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
}

.title {
  font-size: 16px;
  font-weight: bold;
  color: #2d3748;
}

.meta {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag {
  font-size: 11px;
  color: #718096;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  padding: 2px 8px;
  border-radius: 10px;
}

.footer {
  text-align: center;
  padding: 16px;
  font-size: 12px;
  color: #a0aec0;
}

.fab {
  position: fixed;
  right: 22px;
  bottom: 36px;
  width: 56px;
  height: 56px;
  border-radius: 28px;
  background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6px 16px rgba(255, 107, 107, 0.4);
}

.plus {
  color: #fff;
  font-size: 32px;
  line-height: 1;
  margin-top: -4px;
}
</style>
