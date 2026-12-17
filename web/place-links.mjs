const regions=new Set('AB BC MB NB NL NS NT NU ON PE QC SK YT'.split(' '));

// Only published, ID-matched Parks Canada locations may become radius searches.
// A register locality may be a municipality or a named area. Keep it a search.
export function placeLinks(record, mapped) {
  if (!regions.has(record.province)) return [];
  const group=record.province.toLowerCase();
  if (mapped?.id===record.id && Array.isArray(mapped.point) && mapped.point.length===2 &&
      mapped.point.every(Number.isFinite)) {
    const [lon,lat]=mapped.point;
    if (lat>=41 && lat<=84 && lon>=-142 && lon<=-51) {
      const point=lat.toFixed(6)+','+lon.toFixed(6);
      const out=[['Official names within 10 km in '+record.province, '/namesforget/#group='+group+'&near='+point+'&km=10']];
      if(group==='bc' && lat>=48 && lat<=61 && lon>=-140 && lon<=-113)
        out.push(['Look up nearby BC naming decisions','/bcplacenames/#near='+point+'&km=10']);
      return out;
    }
  }
  const place=record.place?.split('/')[0].trim();
  if(!place || place.length<2 || place.length>100 || /[0-9"<>]/.test(place)) return [];
  return [['Search Canadian names for “'+place+'” in '+record.province,
           '/namesforget/#'+new URLSearchParams({q:'"'+place+'"',group})]];
}

export function sharedArea(params) {
  const keys=['nearLat','nearLon','nearKm'];
  if (!keys.some(key=>params.has(key))) return null;
  const raw=keys.map(key=>params.get(key));
  const [lat,lon,km]=raw.map(Number);
  if (keys.some((key,i)=>params.getAll(key).length!==1 || !/^-?\d{1,3}(?:\.\d+)?$/.test(raw[i])) ||
      Math.abs(lat)>90 || Math.abs(lon)>180 || km<1 || km>250)
    throw new Error('This nearby link has invalid or missing coordinates or radius. Enter a point and choose a radius from 1 to 250 km.');
  return {lat,lon,km};
}
