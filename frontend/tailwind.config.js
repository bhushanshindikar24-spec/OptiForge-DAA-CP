/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Pure White, Crisp Black, and Single Hint of Blue (#2563EB)
        white: '#FFFFFF',
        black: '#0A0A0A',
        surface: {
          50: '#F9FAFB',
          100: '#F3F4F6',
          200: '#E5E7EB',
          300: '#D1D5DB',
        },
        slate: {
          400: '#9CA3AF',
          500: '#6B7280',
          600: '#4B5563',
          700: '#374151',
          800: '#1F2937',
          900: '#111827',
        },
        // Single unified hint of blue across entire platform
        blue: {
          DEFAULT: '#2563EB',
          50: '#EFF6FF',
          100: '#DBEAFE',
          600: '#2563EB',
          700: '#1D4ED8',
        },
        success: '#10B981',
        danger: '#EF4444',
      },
      fontFamily: {
        serif: ["'Times New Roman'", 'Times', 'serif'],
        sans: ["'Avenir Light'", "'Avenir Next'", 'Avenir', 'system-ui', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      boxShadow: {
        'clean': '0 2px 8px -2px rgba(0, 0, 0, 0.05)',
        'clean-hover': '0 12px 24px -4px rgba(0, 0, 0, 0.08)',
        'clean-blue': '0 4px 16px 0 rgba(37, 99, 235, 0.20)',
      }
    },
  },
  plugins: [],
}
