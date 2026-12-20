import type { CapacitorConfig } from "@capacitor/cli";

/* ------------------------------------------------------------------ */
/*  Capacitor — full Android app wrapper for the Quest 3 Horizon sim   */
/*                                                                     */
/*  The web app is a static export (STATIC_EXPORT=1 npm run build →    */
/*  out/), bundled into an Android WebView shell with:                 */
/*                                                                     */
/*  • androidScheme "https" → the WebView origin is https://localhost, */
/*    a SECURE CONTEXT, so getUserMedia (passthrough camera + hand     */
/*    tracking) works exactly like on the deployed site                */
/*  • CAMERA permission in AndroidManifest.xml (added in the native     */
/*    project) — Capacitor's BridgeWebChromeClient forwards the        */
/*    WebView permission request to the Android runtime permission      */
/*    dialog automatically                                            */
/*  • sensorLandscape + immersive sticky + keep-screen-on for         */
/*    Cardboard viewer use (wired in MainActivity / styles)            */
/*                                                                     */
/*  Build flow (see ANDROID.md):                                       */
/*    STATIC_EXPORT=1 npm run build && npx cap sync android            */
/* ------------------------------------------------------------------ */

const config: CapacitorConfig = {
  appId: "com.horizon.quest3sim",
  appName: "Quest 3 Horizon Sim",
  webDir: "out",
  server: {
    /* secure-context origin inside the WebView (camera + service
       worker + all web APIs behave like production) */
    androidScheme: "https",
  },
  android: {
    /* the sim is a landscape-only VR experience */
    allowMixedContent: false,
    webContentsDebuggingEnabled: false,
  },
};

export default config;
