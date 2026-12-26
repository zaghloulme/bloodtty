import { defineConfig } from 'astro/config';


export default defineConfig({
  site: 'https://bloodtty.org',
  output: 'static',
  trailingSlash: 'always',
  build: {
    format: 'directory',
  },
  devToolbar: {
    enabled: false,
  },
});
