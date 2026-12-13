
import { createRouter, createWebHistory } from "vue-router";

const routes = [
  {
    path: "/",
    name: "home",
    component: () => import("../views/CatalogView.vue"),
  },
  {
    path: "/product/:id",
    name: "product-detail",
    component: () => import("../views/DetailView.vue"),
  },
  {
    path: "/comparison",
    name: "comparison",
    component: () => import("../views/ComparisonView.vue"),
  },
  {
    path: "/premium",
    name: "premium",
    component: () => import("../views/PremiumView.vue"),
  },
  {
    path: "/wishlist",
    name: "wishlist",
    component: () => import("../views/WishlistView.vue"),
  },
  {
    path: "/history",
    name: "history",
    component: () => import("../views/HistoryView.vue"),
  },
  {
    path: "/verify-email",
    name: "verify-email",
    component: () => import("../views/VerifyEmailView.vue"),
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;
