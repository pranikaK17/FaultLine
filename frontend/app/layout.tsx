import "./globals.css";
import { ReactNode } from "react";
import NavShell from "@/components/ui/NavShell";
import Providers from "@/components/ui/Providers";

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>
          <NavShell>{children}</NavShell>
        </Providers>
      </body>
    </html>
  );
}
