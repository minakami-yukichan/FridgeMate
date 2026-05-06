<template>
  <view class="recipe-card" @click="handleCardClick">
    <view class="image-wrapper">
      <!-- Fallback image logic if image_url is empty -->
      <image 
        class="recipe-img" 
        :src="recipe.image_url || defaultImg" 
        mode="aspectFill"
      ></image>
      <view v-if="recipe.source === 'private'" class="private-badge">私人</view>
      <view class="difficulty-badge" :class="difficultyClass">
        {{ recipe.difficulty_level }}
      </view>
    </view>
    
    <view class="content">
      <text class="title">{{ recipe.recipe_name }}</text>
      
      <view class="tags-row">
        <text class="tag">{{ recipe.cuisine_type }}</text>
        <text class="tag">{{ recipe.flavor_type }}</text>
      </view>
      
      <view class="footer-row">
        <text class="time" v-if="recipe.cooking_time > 0">⏱ {{ recipe.cooking_time }}分钟</text>
        <text class="time" v-else>⏱ —</text>
        <text class="match-rate" v-if="recipe.match_rate !== undefined">
          匹配度: {{ (recipe.match_rate * 100).toFixed(0) }}%
        </text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  recipe: {
    type: Object,
    required: true
  }
});

// A dummy default image for aesthetic purposes if backend returns null
const defaultImg = 'https://images.unsplash.com/photo-1498837167339-4705a201c107?q=80&w=500&auto=format&fit=crop';

const difficultyClass = computed(() => {
  switch(props.recipe.difficulty_level) {
    case '简单': return 'badge-easy';
    case '中等': return 'badge-medium';
    case '困难': return 'badge-hard';
    default: return 'badge-easy';
  }
});

const handleCardClick = () => {
  const matchRate = props.recipe.match_rate || 0;
  const id = props.recipe.recipe_id;
  const url =
    props.recipe.source === 'private'
      ? `/pages/private-recipe/detail?id=${id}&match_rate=${matchRate}`
      : `/pages/recipe/detail?id=${id}&match_rate=${matchRate}`;
  uni.navigateTo({ url });
};
</script>

<style lang="scss" scoped>
.recipe-card {
  width: 172px;
  background-color: #fff;
  border-radius: $uni-border-radius-lg;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(0,0,0,0.06);
  margin-right: 10px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;

  .image-wrapper {
    position: relative;
    width: 100%;
    height: 120px;

    .recipe-img {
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
    }
    .badge-easy { background-color: $uni-color-success; }
    .badge-medium { background-color: $uni-color-warning; }
    .badge-hard { background-color: $uni-color-error; }
  }

  .content {
    padding: 12px;
    display: flex;
    flex-direction: column;

    .title {
      font-size: 15px;
      font-weight: 600;
      color: $uni-text-color;
      margin-bottom: 6px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .tags-row {
      display: flex;
      flex-wrap: nowrap;
      gap: 6px;
      margin-bottom: 10px;

      .tag {
        font-size: 10px;
        color: $uni-color-primary;
        background-color: rgba(255, 107, 107, 0.1);
        padding: 2px 6px;
        border-radius: 4px;
      }
    }

    .footer-row {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .time {
        font-size: 12px;
        color: $uni-text-color-grey;
      }

      .match-rate {
        font-size: 12px;
        color: $uni-color-error;
        font-weight: bold;
      }
    }
  }
}
</style>
