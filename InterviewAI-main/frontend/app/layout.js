import "./globals.css";

export const metadata = {
  title: "InterviewAI",
  description: "AI-powered personalized mock interviews",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}