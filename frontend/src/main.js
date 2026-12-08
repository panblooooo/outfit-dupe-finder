import { createApp } from "vue";
import App from "./App.vue";
import router from "./router";

import "./tailwind.css";
import "./styles.css";
import "./advanced-filters.css";
import "./wishlist-page.css";
import "./history-page.css";

createApp(App).use(router).mount("#root");