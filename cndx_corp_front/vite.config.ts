import { vitePlugin as remix } from "@remix-run/dev";
import { defineConfig, loadEnv  } from "vite";
import tsconfigPaths from "vite-tsconfig-paths";

declare module "@remix-run/node" {
  interface Future {
    v3_singleFetch: false;
  }
}

export default defineConfig(({ mode }) => {

  const env = loadEnv(mode, process.cwd(), "VITE_");
  console.log(`Loaded .env.${mode}`);

  return {
    define: {
      "process.env": env,
    },
    plugins: [
      remix({
        future: {
          v3_fetcherPersist: true,
          v3_relativeSplatPath: true,
          v3_throwAbortReason: true,
          v3_singleFetch: false,
          v3_lazyRouteDiscovery: true,
        },
      }),
      tsconfigPaths(),
    ],
    // server: {
    //   historyApiFallback: true,
    // },
  };
});
