/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_APEX_FIXTURES?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
