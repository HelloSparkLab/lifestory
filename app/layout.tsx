import type { Metadata, Viewport } from "next"
import "./globals.css"

export const metadata: Metadata = {
  title: "人生影像 - 让每段岁月都闪耀光芒",
  description: "为父母定制专属的人生纪录片，记录他们的故事，传承家族记忆",
  keywords: ["人生影像", "家族记忆", "纪录片", "父母礼物", "人生故事"],
  authors: [{ name: "HelloSparkLab" }],
  openGraph: {
    title: "人生影像 - 让每段岁月都闪耀光芒",
    description: "为父母定制专属的人生纪录片",
    type: "website",
  },
}

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  userScalable: false,
  viewportFit: "cover",
  themeColor: "#0d0d0d",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN" className="dark">
      <head>
        <link rel="icon" href="/favicon.ico" sizes="any" />
        <link rel="apple-touch-icon" href="/apple-icon.png" />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
      </head>
      <body className="min-h-screen bg-[#0d0d0d] text-white antialiased">
        {children}
      </body>
    </html>
  )
}

