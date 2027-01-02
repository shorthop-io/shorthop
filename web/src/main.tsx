import { start } from "./i18n/load";
import "./styles.css";

// The language first, then the app: its modules call tr() while they load (the navigation, tabs).
start().then(() => import("./shell"));
