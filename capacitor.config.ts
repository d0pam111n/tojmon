import { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.tojmon.app',
  appName: 'Tojmon',
  webDir: 'out',
  backgroundColor: '#ffffff',
  server: {
    url: 'https://d0pam1n.runs-on.dev',
    cleartext: false,
  },
};

export default config;
