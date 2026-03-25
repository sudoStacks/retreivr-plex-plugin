TITLE = 'Retreivr'
PREFIX = '/video/retreivr'
ICON = 'icon-default.png'
ART = 'art-default.png'

import json
import urllib


def Start():
    ObjectContainer.title1 = TITLE
    DirectoryObject.thumb = R(ICON)
    DirectoryObject.art = R(ART)
    HTTP.CacheTime = 0


@handler(PREFIX, TITLE, thumb=ICON, art=ART)
def MainMenu():
    oc = ObjectContainer(title2='Retreivr')
    if not _core_base_url():
        oc.add(DirectoryObject(
            key=Callback(SetupHelp),
            title='Setup Required',
            summary='Configure the Retreivr Core Base URL in Preferences before testing search or downloads.'
        ))
    oc.add(DirectoryObject(key=Callback(BackendStatus), title='Backend Status'))
    oc.add(DirectoryObject(key=Callback(RetreivrUiUrl), title='Retreivr UI URL'))
    oc.add(InputDirectoryObject(key=Callback(SearchArtists), title='Search Artists', prompt='Artist name'))
    oc.add(PrefsObject(title='Preferences'))
    return oc


@route(PREFIX + '/setup')
def SetupHelp():
    return ObjectContainer(
        title2='Setup Required',
        no_cache=True,
        header='Retreivr Setup',
        message='Open Preferences and set the Retreivr Core Base URL. In most setups, the Resolution API Base URL and Retreivr Core Base URL should both point to the same Retreivr server root, such as http://retreivr:8000.'
    )


@route(PREFIX + '/status')
def BackendStatus():
    core = _get_json(_core_base_url(), 'health', _core_api_key())
    resolution = _get_json(_resolution_base_url(), 'health', _resolution_api_key())
    lines = []
    lines.append('Retreivr Core: %s' % ('reachable' if core is not None else 'unreachable'))
    lines.append('Core URL: %s' % (_core_base_url() or 'not configured'))
    lines.append('Resolution API: %s' % ('reachable' if resolution is not None else 'unreachable'))
    lines.append('Resolution URL: %s' % (_resolution_base_url() or 'not configured'))
    return ObjectContainer(
        title2='Backend Status',
        no_cache=True,
        header='Retreivr Backend Status',
        message='\n'.join(lines)
    )


@route(PREFIX + '/ui')
def RetreivrUiUrl():
    url = _core_base_url() or 'Retreivr Core Base URL is not configured.'
    return ObjectContainer(
        title2='Retreivr UI URL',
        no_cache=True,
        header='Open Retreivr UI',
        message='Open this URL in a browser:\n\n%s' % url
    )


@route(PREFIX + '/search')
def SearchArtists(query):
    if not _core_base_url():
        return SetupHelp()
    payload = _get_json(
        _core_base_url(),
        'api/music/search?artist=%s&album=&track=&mode=artist&offset=0&limit=50' % _quote(query),
        _core_api_key()
    ) or {}
    artists = payload.get('artists') or []
    oc = ObjectContainer(title2='Artists')
    if not artists:
        return ObjectContainer(title2='Artists', header='No Results', message='No artists found.')
    for item in artists:
        name = _text(item.get('name'))
        artist_mbid = _text(item.get('artist_mbid') or item.get('id'))
        subtitle = ' • '.join([part for part in [_text(item.get('country')), _text(item.get('disambiguation'))] if part])
        oc.add(DirectoryObject(
            key=Callback(ViewAlbums, artist=name, artist_mbid=artist_mbid),
            title=name,
            summary=subtitle or artist_mbid
        ))
    return oc


@route(PREFIX + '/albums')
def ViewAlbums(artist, artist_mbid=''):
    if not _core_base_url():
        return SetupHelp()
    payload = _get_json(
        _core_base_url(),
        'api/music/albums/search?q=%s&artist_mbid=%s&limit=50' % (_quote(artist), _quote(artist_mbid)),
        _core_api_key()
    ) or {}
    albums = payload.get('album_candidates') or payload if isinstance(payload, list) else []
    oc = ObjectContainer(title2=artist or 'Albums')
    if not albums:
        return ObjectContainer(title2='Albums', header='No Albums', message='No albums found.')
    for item in albums:
        title = _text(item.get('title'))
        release_group = _text(item.get('release_group_mbid') or item.get('release_group_id') or item.get('album_id'))
        year = _text(item.get('first_release_date'))[:4]
        summary = ' '.join([part for part in [_text(item.get('artist') or item.get('artist_credit')), ('(%s)' % year) if year else ''] if part]).strip()
        oc.add(DirectoryObject(
            key=Callback(ViewAlbumActions, title=title, release_group_mbid=release_group),
            title=title,
            summary=summary or release_group
        ))
    return oc


@route(PREFIX + '/album')
def ViewAlbumActions(title, release_group_mbid):
    oc = ObjectContainer(title2=title or 'Album')
    oc.add(DirectoryObject(
        key=Callback(ViewTracks, title=title, release_group_mbid=release_group_mbid),
        title='View Tracks',
        summary='Inspect track list and queue individual tracks'
    ))
    oc.add(DirectoryObject(
        key=Callback(DownloadAlbum, title=title, release_group_mbid=release_group_mbid),
        title='Download Album',
        summary='Queue full album in Retreivr'
    ))
    return oc


@route(PREFIX + '/tracks')
def ViewTracks(title, release_group_mbid):
    if not _core_base_url():
        return SetupHelp()
    payload = _get_json(
        _core_base_url(),
        'api/music/albums/%s/tracks?limit=200' % _quote(release_group_mbid),
        _core_api_key()
    ) or {}
    tracks = payload.get('tracks') if isinstance(payload, dict) else payload
    tracks = tracks or []
    tracks = [track for track in tracks if track and track.get('recording_mbid')]
    tracks = sorted(tracks, key=lambda x: (int(x.get('disc_number') or 0), int(x.get('track_number') or 0)))
    oc = ObjectContainer(title2=title or 'Tracks')
    if not tracks:
        return ObjectContainer(title2='Tracks', header='No Tracks', message='No tracks found.')
    for item in tracks:
        track_title = _text(item.get('track'))
        track_number = int(item.get('track_number') or 0)
        label = ('%02d. ' % track_number if track_number else '') + track_title
        oc.add(DirectoryObject(
            key=Callback(DownloadTrack, payload=json.dumps({
                'recording_mbid': item.get('recording_mbid'),
                'release_mbid': item.get('release_mbid') or item.get('mb_release_id'),
                'release_group_mbid': item.get('release_group_mbid') or item.get('mb_release_group_id'),
                'artist': item.get('artist'),
                'track': item.get('track'),
                'album': item.get('album'),
                'release_year': item.get('release_year'),
                'track_number': item.get('track_number'),
                'disc_number': item.get('disc_number'),
                'duration_ms': item.get('duration_ms'),
                'media_mode': 'music'
            })),
            title=label,
            summary=_text(item.get('recording_mbid'))
        ))
    return oc


@route(PREFIX + '/download/album')
def DownloadAlbum(title, release_group_mbid):
    if not _core_base_url():
        return SetupHelp()
    payload = _post_json(
        _core_base_url(),
        'api/music/album/download',
        {'release_group_mbid': release_group_mbid, 'media_mode': 'music'},
        _core_api_key()
    ) or {}
    queued = int(payload.get('tracks_enqueued') or 0)
    message = 'Album queued: %d tracks.' % queued if queued > 0 else 'Album request completed with 0 queued tracks.'
    return ObjectContainer(title2=title or 'Album', no_cache=True, header='Retreivr', message=message)


@route(PREFIX + '/download/track')
def DownloadTrack(payload):
    if not _core_base_url():
        return SetupHelp()
    request_payload = json.loads(payload)
    result = _post_json(_core_base_url(), 'api/music/enqueue', request_payload, _core_api_key()) or {}
    if result.get('created'):
        message = 'Track queued.'
    else:
        reason = _text(result.get('dedupe_reason'))
        message = 'Track not queued%s' % ((' (%s).' % reason) if reason else '.')
    return ObjectContainer(title2='Track', no_cache=True, header='Retreivr', message=message)


def _resolution_base_url():
    return _trim_pref('resolution_api_base_url')


def _resolution_api_key():
    return _trim_pref('resolution_api_key')


def _core_base_url():
    return _trim_pref('retreivr_core_base_url')


def _core_api_key():
    return _trim_pref('retreivr_core_api_key')


def _timeout():
    try:
        return max(1, int(Prefs['request_timeout_seconds']))
    except:
        return 8


def _trim_pref(key):
    try:
        value = Prefs[key]
    except:
        value = ''
    return _text(value).rstrip('/')


def _quote(value):
    return urllib.quote((_text(value)).encode('utf-8'))


def _text(value):
    return (value or '').strip() if isinstance(value, basestring) else (str(value).strip() if value is not None else '')


def _headers(api_key):
    headers = {}
    if api_key:
        headers['Authorization'] = 'Bearer %s' % api_key
    return headers


def _get_json(base_url, relative_path, api_key=''):
    if not base_url:
        return None
    try:
        response = HTTP.Request('%s/%s' % (base_url, relative_path), headers=_headers(api_key), timeout=_timeout())
        return JSON.ObjectFromString(response.content)
    except:
        return None


def _post_json(base_url, relative_path, payload, api_key=''):
    if not base_url:
        return None
    try:
        response = HTTP.Request(
            '%s/%s' % (base_url, relative_path),
            method='POST',
            headers=dict(_headers(api_key), **{'Content-Type': 'application/json'}),
            data=json.dumps(payload),
            timeout=_timeout()
        )
        return JSON.ObjectFromString(response.content)
    except:
        return None
