/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"] },
      colors: {
        ink: "#172b4d",
        muted: "#718096",
        canvas: "#f6f8fb",
        brand: "#315ee7",
      },
      boxShadow: { soft: "0 10px 30px rgba(31, 55, 90, 0.06)" },
    },
  },
  plugins: [],
};
