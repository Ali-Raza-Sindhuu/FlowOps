export const THEME_KEY = "flowops.theme";

/** Runs in <head> before the page paints, so a saved light theme never flashes dark first. */
export const THEME_BOOT = `try{if(localStorage.getItem("${THEME_KEY}")==="light")document.documentElement.dataset.theme="light"}catch(e){}`;
