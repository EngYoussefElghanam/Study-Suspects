import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: { ink: "#151b27", royal: "#435bd5", skywash: "#eff3ff" },
    },
  },
  plugins: [],
};
export default config;
