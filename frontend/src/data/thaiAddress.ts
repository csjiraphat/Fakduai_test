import rawData from './thaiAddress.json'

interface RawDistrict {
  n: string
  s: Array<[string, string]>
}

interface RawProvince {
  p: string
  d: RawDistrict[]
}

const dataset = rawData as RawProvince[]

export const THAI_PROVINCES: readonly string[] = dataset.map((item) => item.p)

export function getDistricts(province: string): string[] {
  const found = dataset.find((item) => item.p === province)
  return found ? found.d.map((dist) => dist.n) : []
}

export function getSubdistricts(
  province: string,
  district: string,
): Array<{ name: string; postalCode: string }> {
  const foundProvince = dataset.find((item) => item.p === province)
  const foundDistrict = foundProvince?.d.find((dist) => dist.n === district)
  return foundDistrict
    ? foundDistrict.s.map(([name, postalCode]) => ({ name, postalCode }))
    : []
}

export function findPostalCode(
  province: string,
  district: string,
  subdistrict: string,
): string | null {
  const sub = getSubdistricts(province, district).find(
    (item) => item.name === subdistrict,
  )
  return sub ? sub.postalCode : null
}
