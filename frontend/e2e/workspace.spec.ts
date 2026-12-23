import {test,expect} from '@playwright/test'
import {readFile} from 'node:fs/promises'
import type {Result} from '../src/model'

test('Dallas query, selection, legend, exports and failures',async ({page})=>{
  await page.route('https://tile.openstreetmap.org/**', r=>r.fulfill({
    contentType:'image/png',body:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=','base64')
  }))
  await page.goto('/')
  const summary = page.locator('.summary b')
  await expect(summary).toHaveText(/^\d+ parks$/)
  const count = await summary.textContent()
  await page.locator('tbody button').first().click()
  await expect(page.locator('.feature')).toBeVisible()
  await page.getByLabel('Close inspection').click()
  await page.getByLabel('City limits').uncheck()
  await page.getByRole('button',{name:/Libraries within one/}).click()
  await expect(summary).toHaveText(/^\d+ libraries$/)
  await page.getByLabel('Library',{exact:true}).selectOption({index:1})
  await page.getByRole('button',{name:/Parks within two/}).click()
  await expect(page.locator('.caption')).toContainText('within 2 mi')
  await page.getByRole('button',{name:'Drop pin'}).click()
  await page.locator('canvas.maplibregl-canvas').click()
  await expect(page.locator('.coords')).toContainText('-96.')
  const response = page.waitForResponse(r=>r.url().endsWith('/api/query'))
  await page.getByRole('button',{name:/Five nearest/}).click()
  const nearest: Result = await (await response).json()
  await expect(summary).toHaveText('5 libraries')
  expect(nearest.plan.op).toBe('nearest')
  await page.getByLabel('Filter rows').fill('zzzzzzzzzzzzzzz')
  await expect(page.locator('tbody tr')).toHaveCount(0)
  for(const format of ['GeoJSON','CSV']){
    const download = page.waitForEvent('download')
    await page.getByRole('button',{name:format}).click()
    const file = await download
    expect(file.suggestedFilename()).toBe('geoagent-dallas.' + format.toLowerCase())
    const content = await readFile(await file.path(),'utf8')
    if(format==='GeoJSON') {
      expect(JSON.parse(content)).toEqual(nearest.results)
    } else {
      const [header,...rows] = content.trimEnd().split(/\r?\n/)
      expect(header).toBe('id,name,address,park_type,owned_by,area_ac,distance_mi')
      expect(rows.map(row=>row.split(',')[0])).toEqual(nearest.results.features.map(f=>f.properties.id))
    }
  }
  await page.getByRole('button',{name:/Count parks/}).click()
  await expect(summary).toHaveText(count!)
  await page.getByRole('button',{name:/Method/}).click()
  await expect(page.locator('article')).toContainText('EPSG:32614')
  await page.getByLabel('Spatial question').fill('parks named zzzzzzzzzzzzzzz')
  await page.getByRole('button',{name:'Run analysis'}).click()
  await expect(summary).toHaveText('0 parks')
  await page.getByLabel('Spatial question').fill('execute shell')
  await page.getByRole('button',{name:'Run analysis'}).click()
  await expect(page.locator('.error')).toContainText('Unsupported')
  await expect(page.locator('.downloads')).toHaveCount(0)
  await expect(page.locator('.warning')).toHaveCount(0)
})
