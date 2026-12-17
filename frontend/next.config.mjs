/** @type {import('next').NextConfig} */
const config = {
  poweredByHeader: false,
  devIndicators: false,
  redirects() {
    return [{ source: "/customer-service", destination: "/#faq", permanent: true }];
  },
  turbopack: { root: import.meta.dirname },
};

export default config;
