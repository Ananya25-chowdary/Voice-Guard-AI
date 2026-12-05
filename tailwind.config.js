/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060b18",
          900: "#0b1326",
          800: "#111d38",
          700: "#1a2a4d",
        },
      },
    },
  },
  plugins: [],
};
