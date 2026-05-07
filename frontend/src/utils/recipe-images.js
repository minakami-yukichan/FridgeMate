/**
 * 菜谱图片映射表
 * 针对后端返回 image_url 为 null 的情况，根据菜名进行前端匹配。
 */

const RECIPE_IMAGE_MAP = {
  '番茄炒蛋': '/static/recipes/tomato-egg.png',
  '西红柿炒鸡蛋': '/static/recipes/tomato-egg.png',
  '青椒牛肉丝': '/static/recipes/beef-pepper.png',
  '蒜蓉西兰花': 'https://images.unsplash.com/photo-1584270354949-c26b0d5b4a0c?auto=format&fit=crop&q=80&w=800',
  '咖喱鸡腿饭': 'https://images.unsplash.com/photo-1588166524941-3bf61a9c41db?auto=format&fit=crop&q=80&w=800',
  '金枪鱼玉米沙拉': 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&q=80&w=800',
  '宫保鸡丁': 'https://images.unsplash.com/photo-1525755662778-989d0524087e?auto=format&fit=crop&q=80&w=800',
  '麻婆豆腐': 'https://images.unsplash.com/photo-1541696490-8744a5db0228?auto=format&fit=crop&q=80&w=800',
  '红烧肉': 'https://images.unsplash.com/photo-1603073163308-9654c3fb70b5?auto=format&fit=crop&q=80&w=800',
  '清蒸鱼': 'https://images.unsplash.com/photo-1519708227418-c8fd9a32b7a2?auto=format&fit=crop&q=80&w=800',
};

/**
 * 获取菜谱图片
 * @param {string} name 菜名
 * @param {string} backendUrl 后端返回的 URL
 * @returns {string} 最终展示的图片 URL
 */
export const getRecipeImage = (name, backendUrl) => {
  // 1. 如果后端有图，优先用后端的
  if (backendUrl && backendUrl !== 'null' && backendUrl !== '') {
    return backendUrl;
  }
  
  // 2. 如果后端没图，去映射表里找
  if (name && RECIPE_IMAGE_MAP[name]) {
    return RECIPE_IMAGE_MAP[name];
  }
  
  // 3. 兜底逻辑：返回本地占位图路径 (需要符合 Uni-app 的静态资源引用方式)
  return '/static/default-recipe.png';
};

export default RECIPE_IMAGE_MAP;
