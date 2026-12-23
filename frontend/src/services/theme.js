import {readStorage,writeStorage} from './api.js';
const KEY='tiffin.theme.v1';
export function loadTheme(){return readStorage(KEY,'light')==='dark'?'dark':'light';}
export function saveTheme(theme){writeStorage(KEY,theme==='dark'?'dark':'light');}
