// Headless Linux CI; keep normal browser testing available through the default Angular config.
module.exports = config => config.set({
  frameworks: ['jasmine', '@angular-devkit/build-angular'],
  plugins: [require('karma-jasmine'), require('karma-chrome-launcher'), require('@angular-devkit/build-angular/plugins/karma')],
  browsers: ['ChromeHeadlessNoSandbox'],
  customLaunchers: { ChromeHeadlessNoSandbox: { base: 'ChromeHeadless', flags: ['--no-sandbox', '--disable-dev-shm-usage'] } },
  reporters: ['progress'], singleRun: true, browserNoActivityTimeout: 120000,
});
