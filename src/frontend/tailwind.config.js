/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          50: "#f4f7f8",
          100: "#e3eaed",
          200: "#c5d3d9",
          300: "#9bb2bc",
          400: "#6d8d9b",
          500: "#527280",
          600: "#445e6b",
          700: "#3a4f5a",
          800: "#33434c",
          900: "#2d3941",
          950: "#1a2228",
        },
        accent: {
          50: "#eefbf7",
          100: "#d6f5eb",
          200: "#b0ead8",
          300: "#7cd9c0",
          400: "#45bfa2",
          500: "#22a388",
          600: "#15836e",
          700: "#12695a",
          800: "#125449",
          900: "#11453d",
        },
      },
      fontFamily: {
        sans: ['"Source Sans 3"', "ui-sans-serif", "system-ui", "sans-serif"],
        display: ['"Fraunces"', "Georgia", "serif"],
      },
      boxShadow: {
        panel: "0 1px 2px rgb(26 34 40 / 6%), 0 8px 24px rgb(26 34 40 / 6%)",
      },
    },
  },
  plugins: [],
};
