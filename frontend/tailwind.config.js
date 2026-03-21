export default {
    content: ["./index.html", "./src/**/*.{ts,tsx}"],
    theme: {
        extend: {
            colors: {
                ink: "#06131d",
                mist: "#e9f4f8",
                signal: "#23c9a9",
                accent: "#ff8f3f",
                panel: "#102432",
                card: "#ECF0F7",
                "input-bg": "#F8F8FB",
                "input-border": "#DFE5F1",
                "input-text": "#4B5462",
                "title-h1": "#1D7ADA",
                "title-h2": "#263B68",
                "btn-text": "#F8F8FB",
                "bg-base": "#6399D2",
            },
            boxShadow: {
                glow: "0 4px 24px rgba(0, 0, 0, 0.12)",
            },
            fontFamily: {
                sans: ["IBM Plex Sans", "Segoe UI", "sans-serif"],
            },
        },
    },
    plugins: [],
};
