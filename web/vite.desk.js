import {defineConfig} from "vite";

export default defineConfig({
  base:"./",publicDir:false,
  build:{outDir:"dist-desk",rollupOptions:{input:"desk.html"}}
});
