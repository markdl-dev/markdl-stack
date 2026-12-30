# frozen_string_literal: true
require 'yaml'
require 'json'
require 'tempfile'
Dir.chdir(File.expand_path('..', __dir__))

def load_source(file)
  text = File.read("catalog/#{file}.yaml")
  check_keys = lambda do |node|
    if node.mapping?
      keys = node.children.each_slice(2).map { |key, _| key.value }
      abort "Duplicate key in #{file}" unless keys == keys.uniq
    end
    node.children&.each { |child| check_keys.call(child) }
  end
  check_keys.call(YAML.parse(text))
  YAML.safe_load(text)
end

def clean(text)
  text.gsub(/\[([^\]]+)\]\([^)]+\)/, '\1').delete('`*').gsub(/\s+/, ' ').strip
end

def fields(row, *keys)
  keys.each do |key|
    val = row.fetch(key)
    abort "Invalid #{key} on #{row['id']}" unless val.is_a?(String) && !val.strip.empty?
  end
  abort "Invalid id" unless row['id'].match?(/\A[a-z0-9]+(?:[.-][a-z0-9]+)*\z/)
end

version = File.read('VERSION').strip
abort 'Invalid VERSION' unless version.match?(/\A\d+\.\d+\.\d+\z/)
sections = load_source('skills')
recipes = load_source('combos')
skills = {}
tables = {}
sections.each do |heading, rows|
  abort "Empty section #{heading}" if rows.empty?
  tables[heading] = rows.map do |row|
    fields(row, 'id', 'title', 'path', 'description', 'type', 'usage', 'credit')
    id, path, title, usage, agent = row.values_at('id','path','title','usage','agent')
    abort "Repository-only check #{id} belongs in the maintenance guide" if path.start_with?('.agents/', '.claude/', '.codex/') || row['type'] == 'Project-local skill'
    abort "Invalid trigger #{id}" unless usage.match?(/\A`[\$\/]#{Regexp.escape(id)}(?:\s|`)/)
    abort "Unsafe source #{path}" unless path.match?(%r{\A(?:https://[\w.-]+/)?[\w./#-]+\z}) && !path.include?('..')
    unless path.start_with?('https://')
      file = path.split('#').first
      abort "Missing source #{path}" unless !file.start_with?('/') && File.file?(file)
      if file.end_with?('SKILL.md')
        abort "Mismatched skill #{id}" unless File.read(file).match?(/^name:\s*['"]?#{Regexp.escape(id)}['"]?\s*$/)
      end
    end
    abort "Invalid status #{id}" unless [nil, 'evaluating'].include?(row['status'])
    abort "Invalid installer #{id}" unless [nil,'npx'].include?(row['install'])
    if row['install'] && (row['type'].start_with?('Built-in', 'External command') || path.start_with?('docs/'))
      abort "Standalone install unavailable for #{id}"
    end
    evaluating = row['status'] == 'evaluating'
    entry = {slug: id, name: title, path: path, group: heading, type: row['type'],
             description: clean(row['description']), credit: clean(row['credit']),
             evaluating: evaluating, install: row['install']}
    if row['guide']
      guide = row['guide']
      abort "Invalid guide #{id}" unless guide.is_a?(Array) && guide.size == 3 && guide.all? { |line| line.is_a?(String) && !line.empty? }
      entry[:guide] = guide
    end
    if row['example']
      fields(row, 'example', 'outcome')
      entry[:example] = row.values_at('example', 'outcome')
    end
    if agent
      abort "Invalid package #{id}" unless id == 'review-loop' && %w[claude codex].include?(agent)
      pair = skills[id] ||= {slug: id, name: 'Review Loop', group: heading, evaluating: evaluating}
      abort "Duplicate package #{id}" if pair[agent]
      pair[agent] = entry
      pair[:example] = entry[:example] if entry[:example]
    else
      abort "Duplicate or reserved skill #{id}" if skills.key?(id) || %w[app-checks review-loop].include?(id)
      skills[id] = entry
    end
    cells = ["[#{title}](#{path})", usage, (evaluating ? '*Still evaluating.* ' : '') + row['description'], row['type'], row['credit']]
    abort "Invalid table cell #{id}" if cells.any? { |cell| cell.match?(/[|\n]/) }
    "| #{cells.join(' | ')} |"
  end.join("\n")
end
pair = skills['review-loop']
abort 'Incomplete Review Loop' if pair && !(pair['codex'] && pair['claude'])
abort 'Missing combos' if recipes.empty?
notes = []
combos = recipes.map do |row|
  fields(row, 'id', 'title', 'notes')
  abort 'Invalid combo mode' unless [nil,'choices','sequence'].include?(row['mode'])
  fields(row, 'summary') if row.key?('summary')
  choices = {}
  opening = []
  {'starters'=>'Choose a starting point', 'experiments'=>'Optional fast proof of concept'}.each do |key, label|
    next unless row.key?(key)
    items = row.fetch(key)
    abort "Invalid #{key}" unless items.is_a?(Array) && !items.empty? && row.fetch('mode','sequence') == 'sequence'
    choices[key] = items.map do |item|
      entry = skills.fetch(item.fetch('skill'))
      hint = item.fetch('when')
      abort "Invalid hint" unless hint.is_a?(String) && !hint.strip.empty?
      {skill: entry[:slug], when: hint}
    end
    lines = choices[key].map do |choice|
      entry = skills.fetch(choice[:skill])
      status = entry[:evaluating] ? ' (still evaluating)' : ''
      "- [#{entry[:name]}](#{entry[:path] || 'docs/tools/review-loop.md'})#{status} — #{choice[:when]}"
    end
    opening << "**#{label}**\n\n#{lines.join("\n")}"
  end
  steps = row.fetch('steps')
  ids = steps.map { |step| step.is_a?(String) ? step : step.fetch('skill') }
  optional = steps.grep(Hash).select { |step| step['optional'] == true }.map { |step| step['skill'] }
  abort "Invalid steps #{row['id']}" if ids.empty? || ids.uniq != ids
  links = ids.map do |id|
    if id == 'app-checks'
      'Run project verification'
    else
      entry = skills.fetch(id) { abort "Unknown skill #{id}" }
      path = entry[:path] || 'docs/tools/review-loop.md'
      "[#{entry[:name]}](#{path})" + (optional.include?(id) ? ' (optional)' : '')
    end
  end
  alternatives = choices.values.flatten.map { |item| item[:skill] }
  abort "Repeated combo skill" unless (ids + alternatives).uniq.size == ids.size + alternatives.size
  route = links.join(row['mode']=='choices' ? ' · ' : ' → ')
  opening << '**When ready to build**' unless opening.empty?
  notes << (["### #{row['title']}"] + opening + [route, row['notes'].strip]).join("\n\n")
  {slug: row['id'], title: row['title'], art: row['art'], ids: ids, optional: optional,
   mode: row.fetch('mode','sequence'), body: clean(row.fetch('summary', row['notes']))}.merge(choices)
end
abort 'Duplicate combo' unless combos.map { |c| c[:slug] }.uniq.size == combos.size
readme = File.read('README.md')
heading = nil
seen = []
readme = readme.gsub(/^\#{3,4} (.+)$|(?:^\| \[.*\n)+/) do |block|
  if block.start_with?('#')
    heading = block.sub(/^#+ /,'')
    block
  else
    seen << heading
    tables.fetch(heading) + "\n"
  end
end
abort 'README sections differ from catalog' unless seen.sort == sections.keys.sort
readme.sub!(/Collection version: \[[\d.]+\]/, "Collection version: [#{version}]")
abort 'Missing combo section' unless readme.sub!(/^## Spell combinations\n.*?(?=^## Documentation and attribution)/m) {
  "## Spell combinations\n\nThese are examples. Pick the parts you need.\n\n" + notes.join("\n\n") + "\n\n"
}
retired = load_source('retired')
retired.each do |entry|
  fields(entry, 'id', 'title', 'reason', 'retired', 'commit')
  abort 'Invalid retired record' if skills.key?(entry['id']) || !entry['commit'].match?(/\A[a-f0-9]{40}\z/)
  abort 'Unknown successor' if entry['replacement'] && !skills.key?(entry['replacement'])
end
abort 'Duplicate retired entry' unless retired.map { |r| r['id'] }.uniq.size == retired.size
data = JSON.pretty_generate(schema: 1, retired: retired, version: version, skills: skills.values, combos: combos) + "\n"
outputs = {'README.md'=>readme, 'catalog/catalog.json'=>data}
if ARGV == ['--check']
  outputs.each { |path, body| abort "Regenerate #{path}" unless File.exist?(path) && File.read(path) == body }
elsif ARGV.empty?
  outputs.each do |path, body|
    next if File.exist?(path) && File.read(path) == body
    Tempfile.create('catalog', File.dirname(path)) do |file|
      file.write(body)
      file.close
      File.chmod(0644,file.path)
      File.rename(file.path,path)
    end
  end
else
  abort 'Usage: ruby catalog/build.rb [--check]'
end
