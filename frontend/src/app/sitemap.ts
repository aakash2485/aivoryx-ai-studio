import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  const routes = [
    "", "/about", "/services", "/portfolio", "/case-studies",
    "/blog", "/contact", "/faq", "/demo", "/book",
    "/ai-studio", "/login", "/register",
  ];
  return routes.map((route) => ({
    url: `${base}${route}`,
    lastModified: new Date(),
    changeFrequency: route === "" ? "weekly" : "monthly",
    priority: route === "" ? 1.0 : route === "/services" || route === "/ai-studio" ? 0.9 : 0.7,
  }));
}
