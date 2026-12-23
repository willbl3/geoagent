import {defineConfig} from '@playwright/test'

export default defineConfig({
  testDir:'./e2e', timeout:60000, workers:1,
  use:{baseURL:'http://127.0.0.1:8765', launchOptions:{args:['--enable-unsafe-swiftshader']}},
  webServer:{
    command:process.platform === 'win32' ? 'Start-GeoAgent.cmd -NoBrowser' : 'python -m geoagent.serve --no-browser',
    cwd:'..',
    url:'http://127.0.0.1:8765/',reuseExistingServer:false,timeout:60000
  }
})
