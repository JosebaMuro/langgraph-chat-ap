import type { Metadata } from "next";
import "./globals.css";
import { Inter } from "next/font/google";
import React from "react";
import { NuqsAdapter } from "nuqs/adapters/next/app";

const inter = Inter({
  subsets: ["latin"],
  preload: true,
  display: "swap",
});

export const metadata: Metadata = {
  title: "LangGraph Chat",
  description: "Chat con agente LangGraph",
};

// LangGraph Chat: si la app arranca sin servidor en la URL (Android), se
// recupera el último servidor guardado antes de que React lea la URL.
const restoreServerScript = `(function(){try{var q=new URLSearchParams(location.search);
if(q.get("apiUrl"))return;var a=localStorage.getItem("lgchat:apiUrl"),
g=localStorage.getItem("lgchat:assistantId");if(a&&g){q.set("apiUrl",a);
q.set("assistantId",g);history.replaceState(null,"",location.pathname+"?"+q.toString());}}catch(e){}})();`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es">
      <head>
        <script dangerouslySetInnerHTML={{ __html: restoreServerScript }} />
      </head>
      <body className={inter.className}>
        <NuqsAdapter>{children}</NuqsAdapter>
      </body>
    </html>
  );
}
