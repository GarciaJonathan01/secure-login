import type { Metadata } from "next";
import "./globals.css";


export const metadata: Metadata = {
  title: "Login Seguro - Autenticación Biométrica",
  description: "Proyecto académico de autenticación con verificación facial",
  keywords: ["login seguro", "autenticación biométrica", "reconocimiento facial", "seguridad"],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es" className="dark">
      <body className="font-sans antialiased">
        <div className="min-h-screen bg-gradient-animated pattern-dots">
          {children}
        </div>
      </body>
    </html>
  );
}
