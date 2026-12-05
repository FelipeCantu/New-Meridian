import type { Metadata } from "next";
import Link from "next/link";
import Nav from "@/components/Nav";

export const metadata: Metadata = {
  title: "Shop — New Meridian",
  description: "Official New Meridian merch and music.",
};

export default function Shop() {
  return (
    <>
      <div className="vignette" />
      <div className="grain" />
      <Nav onHome={false} current="/shop" />

      <main className="subpage">
        <div className="sec-label">Official Merch</div>
        <h1 className="subpage-heading">Shop</h1>
        <p className="subpage-body">
          Vinyl, apparel and more from the deep are on their way. Follow along
          to hear first when the store opens.
        </p>
        <Link className="cta-btn" href="/#connect">
          Stay Connected
        </Link>
      </main>
    </>
  );
}
