
import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: { 
        ink: "#23343B",
        royal: "#176B70",
        skywash: "#F0F6F4",
        paper: "#FAF8F3",
        copper: "#BD8059",
        muted: "#68777B",
      },
      borderColor: {
        line: "#E5E7E1", // نقلناها هنا لكي تفهمها خاصية border مباشرة
      },
      fontFamily: {
        sans: ["Arial", "Helvetica", "sans-serif"],
      },
      boxShadow: {
        soft: "0 4px 18px rgba(35, 52, 59, 0.05)",
        card: "0 12px 32px rgba(35, 52, 59, 0.07)",
      },
      borderRadius: {
        panel: "18px",
      },
    },
  },
  // theme: {
  //   extend: {
  //     colors: {
  //       ink: "#23343B",
  //       royal: "#176B70",
  //       skywash: "#F0F6F4",
  //       paper: "#FAF8F3",
  //       copper: "#BD8059",
  //       line: "#E5E7E1",
  //       muted: "#68777B",
  //     },
  //     fontFamily: {
  //       sans: ["Arial", "Helvetica", "sans-serif"],
  //     },
  //     boxShadow: {
  //       soft: "0 4px 18px rgba(35, 52, 59, 0.05)",
  //       card: "0 12px 32px rgba(35, 52, 59, 0.07)",
  //     },
  //     borderRadius: {
  //       panel: "18px",
  //     },
  //   },
  // },
  plugins: [],
};

export default config;



// import type { Config } from "tailwindcss";
// const config: Config = {
//   content: ["./src/**/*.{ts,tsx}"],
//   theme: {
//     extend: {
//       colors: { ink: "#151b27", royal: "#435bd5", skywash: "#eff3ff" },
//     },
//   },
//   plugins: [],
// };
// export default config;
